"""
district_land_regressions.py -- land rents and land values in districts exposed to park tourism.

Unit: district x EICV round, 27 districts outside Kigali City. Data: data/harmonized/district/district-land-prices.csv
(EICV parcel reports aggregated to the district: mean of log rent or value per hectare, in 2014 RWF; the AHS 2024 rent
round is a different survey and is left out). Exposure E_d = share of the district's 2002 population living in
park-adjacent sectors (district-park-exposure-border.csv, from the 62-sector border flag); E_pd is the same share for
sectors whose nearest park is p (Volcanoes, Akagera, Nyungwe, Gishwati-Mukura). Fixed at 2002 so exposure does not respond
to later population moves. District and round fixed effects; standard errors clustered by district, wild cluster
restricted bootstrap p-values (helpers/regression.py::fe_ols).

Sections (python micro-analysis/district_land_regressions.py --list)
  rent_rounds    y_dt = a_d + g_t + sum_{t > 2001} b_t E_d 1[t],   log rent per ha, rounds 2001, 2006, 2011, 2014, 2017.
  first_last     y_dt = a_d + g_t + b E_d 1[2017],                 log rent (2001, 2017) and log value (2001, 2017).
  by_park        y_dt = a_d + g_t + sum_p b_p E_pd 1[2017],        same outcomes; one coefficient per park.
  parcels        parcel-level rent file: every rented parcel in EICV 2011, 2014, 2017 (rent > 0) with parcel, household,
                 crop-mix and district features -> data/harmonized/analysis-panels/eicv_rent_parcels.csv (see build_parcels)
  rent_drivers   what predicts ln rent per ha across parcels: OLS in blocks, post-double-selection lasso for park exposure,
                 gradient boosting with district-held-out cross-validation and grouped permutation importance
                 -> district_rent_drivers.csv, docs/rent_drivers_tables.tex (see section_rent_drivers)
Only 14 districts have any exposure (Nyungwe 5, Volcanoes 4, Akagera 3, Gishwati-Mukura 4; Rubavu and Nyabihu border two
parks), so per-park coefficients rest on 3-5 treated districts. Descriptive; not causal.

Output: output/tables/regressions/district_land_values.csv (rent_rounds, first_last, by_park)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "helpers"))
import paths as P  # noqa: E402
from regression import fe_ols  # noqa: E402
sys.path.insert(0, str(ROOT / "micro-analysis"))

PRICES = P.HARM_DISTRICT / "district-land-prices.csv"
EXPOSURE = P.HARM_DISTRICT / "district-park-exposure-border.csv"
PARKS = ["volcanoes", "akagera", "nyungwe", "gishwati_mukura"]
ROWS = []


def panel(measure: str, rounds) -> pd.DataFrame:
    p = pd.read_csv(PRICES, usecols=["district_id", "source", "round", "measure", "n_parcels", "mean_ln_per_ha"])
    p = p[(p.source == "EICV") & (p.measure == measure) & p["round"].isin(rounds)]
    e = pd.read_csv(EXPOSURE).set_index("district_id")
    p = p.assign(E=p.district_id.map(e.adj_share_pop_2002))
    for k in PARKS:
        p[f"E_{k}"] = p.district_id.map(e[f"pop_share_{k}_2002"])
    return p


def run(d, y, terms, section, spec, label):
    est, n, G = fe_ols(d, y, terms, ["district_id", "round"], "district_id", test=terms)
    for t in terms:
        e = est.loc[t]
        ROWS.append({"section": section, "spec": spec, "outcome": label, "term": t, "coef": e.coef, "se": e.se,
                     "p_wcb": e.p_wcb, "obs": n, "districts": d.district_id.nunique(), "clusters": G,
                     "min_parcels": int(d.n_parcels.min())})
    print(f"[district-land]   {spec}, {label}: " + ", ".join(
        f"{t} {est.loc[t, 'coef']:+.3f} [{est.loc[t, 'p_wcb']:.3f}]" for t in terms), flush=True)


def section_rent_rounds():
    d = panel("rent", (2001, 2006, 2011, 2014, 2017))
    ts = [r for r in (2006, 2011, 2014, 2017)]
    for r in ts:
        d[f"E_x_{r}"] = d.E * (d["round"] == r)
    print(f"[district-land] rent_rounds: {d.district_id.nunique()} districts, {len(d)} district-rounds, min parcels {d.n_parcels.min()}")
    run(d, "mean_ln_per_ha", [f"E_x_{r}" for r in ts], "rent_rounds", "EICV 2001-2017", "Log rent per ha")


def section_first_last():
    for measure, label in (("rent", "Log rent per ha"), ("value", "Log value per ha")):
        d = panel(measure, (2001, 2017))
        d["E_x_2017"] = d.E * (d["round"] == 2017)
        print(f"[district-land] first_last {measure}: {d.district_id.nunique()} districts, {len(d)} district-rounds")
        run(d, "mean_ln_per_ha", ["E_x_2017"], "first_last", "2001 vs 2017", label)


def section_by_park():
    for measure, label in (("rent", "Log rent per ha"), ("value", "Log value per ha")):
        d = panel(measure, (2001, 2017))
        for k in PARKS:
            d[f"E_{k}_x_2017"] = d[f"E_{k}"] * (d["round"] == 2017)
        run(d, "mean_ln_per_ha", [f"E_{k}_x_2017" for k in PARKS], "by_park", "2001 vs 2017, one term per park", label)


# ============================================================================ parcel-level rent drivers
EICV_INT = P.NISR / "Household-Living-Conditions-EICV" / "2_Intermediate"
EICV_PERSON = P.NISR / "Household-Living-Conditions-EICV" / "4_Harmonized" / "H_EICV_person.dta"
CROPS = P.HARM_DISTRICT / "household-crop-value.csv"
PARCELS = P.HARM_PANELS / "eicv_rent_parcels.csv"
KIGALI = {11, 12, 13}
# parcel module per round: file, rent paid over 12 months (RWF), surface area (ares), irrigated, erosion protection
PARCEL_FILES = {
    2011: ("EICV_EICV3_s08c_parcels_clean.dta", "eicv_cost_renting_2011", "eicv_surface_area_2006_2011",
           "eicv_irrigation_use_2011", "eicv_erosion_protection_11_2011"),
    2014: ("EICV_EICV4_CS_s7c_parcels_clean.dta", "eicv_cost_renting_months_2014", "eicv_surface_area",
           "eicv_irrigated_growing_2014", "eicv_protected_erosion_2014"),
    2017: ("EICV_EICV5_CS_s7c_parcels_clean.dta", "eicv_cost_renting_2017", "eicv_surface_area",
           "eicv_irrigated_time_growing_2017", "eicv_erosion_protection_12_2017"),
}
# to 2014 RWF: the round deflators of land-price-parcels.csv (per_ha_2014rwf / (amount / area), median by round)
DEFLATOR = {2011: 1.195539, 2014: 1.0, 2017: 0.840462}
CENSUS_WAVES = (2002, 2012, 2022)


def district_features() -> pd.DataFrame:
    """District x EICV year (2011, 2014, 2017): Census sector features aggregated to the district (population-weighted
    means; density = total residents / total area; park_share = % of residents in sectors touching a park; km_park =
    population-weighted mean distance to the nearest park), linearly interpolated between Census waves."""
    import census_park_regressions as C
    s = C.sector_features()
    s["w"] = s["pop"]
    mean_cols = ["services_sh", "nonfarm_sh", "years", "secondary", "housing", "urban", "km_park", "dist_road",
                 "dist_kigali", "elev", "slope", "rain"]
    rows = []
    for (dist, wave), g in s.groupby(["district_id", "wave"]):
        r = {"district_id": dist, "wave": wave, "density": g["pop"].sum() / g.unit_km2.sum(),
             "park_share": 100 * np.average(g.touch, weights=g.w)}
        r.update({c: np.average(g[c], weights=g.w) for c in mean_cols})
        rows.append(r)
    w = pd.DataFrame(rows)
    out = []
    for y in (2011, 2014, 2017):
        lo = max(v for v in CENSUS_WAVES if v <= y); hi = min(v for v in CENSUS_WAVES if v > y)
        a = (y - lo) / (hi - lo)
        m = w[w.wave == lo].set_index("district_id").drop(columns="wave") * (1 - a) + \
            w[w.wave == hi].set_index("district_id").drop(columns="wave") * a
        out.append(m.reset_index().assign(round=y))
    return pd.concat(out, ignore_index=True)


def household_features(year: int) -> pd.DataFrame:
    """Per household: head's education level (0 none, 1 primary, 2 secondary, 3 tertiary), sex and age, household size,
    % of members aged 16+ with secondary schooling or more (harmonised EICV person file)."""
    cols = ["eicv_year", "eicv_household_id", "eicv_relationship_to_head", "eicv_education_level", "eicv_age", "eicv_sex"]
    p, _ = pyreadstat.read_dta(str(EICV_PERSON), usecols=cols)
    p = p[p.eicv_year == year]
    size = p.groupby("eicv_household_id").size().rename("hh_size")
    ad = p[p.eicv_age >= 16]
    sec = (100 * ad.groupby("eicv_household_id").eicv_education_level.apply(lambda v: (v >= 2).mean())).rename("adult_secondary")
    h = p[p.eicv_relationship_to_head == 1].drop_duplicates("eicv_household_id").set_index("eicv_household_id")
    h = pd.DataFrame({"head_educ": h.eicv_education_level, "head_female": (h.eicv_sex == 2).astype(float), "head_age": h.eicv_age})
    return h.join(size).join(sec).reset_index().rename(columns={"eicv_household_id": "household_id"})


def build_parcels() -> pd.DataFrame:
    """One row per rented parcel (rent paid > 0, area > 0), EICV 2011, 2014, 2017, Kigali City dropped.
      ln_rent_ha     log of annual rent per hectare in 2014 RWF; parcels outside the 1st-99th percentile of the round dropped
      ln_area        log parcel area (ha; the module records ares, divided by 100)
      irrigated, erosion   1 if irrigated in the last 12 months / protected from erosion
      crop shares    share of the household's harvest value (%) in bananas, export crops, horticulture, other; staples omitted
                     (household-crop-value.csv, all of the household's parcels)
      household      head's education, sex, age; household size; % of adults with secondary schooling
      district       Census features of the district interpolated to the survey year (district_features)"""
    parts = []
    for y, (f, rent, area, irr, ero) in PARCEL_FILES.items():
        d, _ = pyreadstat.read_dta(str(EICV_INT / f), usecols=["eicv_district", "eicv_urban", "eicv_cluster", "eicv_household_id",
                                                               "eicv_household_weight", rent, area, irr, ero])
        d[rent], d[area] = pd.to_numeric(d[rent], errors="coerce").astype(float), pd.to_numeric(d[area], errors="coerce").astype(float)
        d = d[(d[rent] > 0) & (d[area] > 0) & ~d.eicv_district.isin(KIGALI)].copy()
        d["area_ha"] = d[area] / 100
        d["rent_2014"] = d[rent] * DEFLATOR[y]
        d["ln_rent_ha"] = np.log((d.rent_2014 / d.area_ha).astype(float))
        lo, hi = d.ln_rent_ha.quantile([0.01, 0.99])
        d = d[d.ln_rent_ha.between(lo, hi)]
        parts.append(pd.DataFrame({"round": y, "district_id": d.eicv_district.astype(int), "cluster": d.eicv_cluster,
                                   "household_id": d.eicv_household_id, "weight": d.eicv_household_weight,
                                   "urban_parcel": (d.eicv_urban == 1).astype(float), "area_ha": d.area_ha, "ln_area": np.log(d.area_ha.astype(float)),
                                   "irrigated": d[irr].map({1: 1.0, 2: 0.0}), "erosion": d[ero].map({1: 1.0, 2: 0.0}),
                                   "rent_2014": d.rent_2014, "ln_rent_ha": d.ln_rent_ha})
                     .merge(household_features(y), on="household_id", how="left"))
    d = pd.concat(parts, ignore_index=True)
    c = pd.read_csv(CROPS).rename(columns={"round": "round"})
    cs = {f"share_value_{k}": f"crop_{k}" for k in ("bananas", "export", "horticulture", "other", "staples")}
    c = c[["round", "household_id"] + list(cs)].rename(columns=cs)
    c[list(cs.values())] *= 100
    d = d.merge(c, on=["round", "household_id"], how="left", validate="m:1")
    d = d.merge(district_features(), on=["district_id", "round"], how="left", validate="m:1")
    d.to_csv(PARCELS, index=False)
    print(f"[rent] parcels: " + ", ".join(f"{y} {n:,}" for y, n in d.groupby("round").size().items())
          + f"; missing crop shares {d.crop_staples.isna().mean():.1%}, head education {d.head_educ.isna().mean():.1%}")
    print(f"[rent] -> {PARCELS}")
    return d


def section_parcels():
    build_parcels()


# Features, by block. Units chosen so OLS coefficients read directly: x 100 = % change in rent per ha per unit.
RENT_BLOCKS = {
    "Park proximity": [("park_share10", "Residents in sectors touching a park (per 10 pp)"),
                       ("ln_km_park", "Log distance to nearest park (district mean, km)")],
    "Density and market access": [("ln_density", "Log residents per km$^2$"), ("ln_dist_road", "Log distance to trunk/primary road"),
                                  ("ln_dist_kigali", "Log distance to Kigali"), ("urban10", "Urban residents (per 10 pp)")],
    "Agro-climate": [("elev100", "Elevation (per 100 m)"), ("slope", "Slope (degrees)"), ("rain100", "Rainfall (per 100 mm)")],
    "District labour and schooling": [("services10", "Services share of workers (per 10 pp)"),
                                      ("secondary10", "Adults with secondary schooling (per 10 pp)")],
    "Parcel": [("ln_area", "Log parcel area (ha)"), ("irrigated", "Irrigated"), ("erosion", "Protected from erosion"),
               ("urban_parcel", "Household in urban area")],
    "Household": [("head_primary", "Head: primary"), ("head_secondary", "Head: secondary"), ("head_tertiary", "Head: tertiary"),
                  ("head_female", "Head female"), ("head_age10", "Head age (per 10 years)"), ("hh_size", "Household size")],
    "Crop mix": [("crop_bananas10", "Bananas (per 10 pp of harvest value)"), ("crop_export10", "Export crops (per 10 pp)"),
                 ("crop_horticulture10", "Horticulture (per 10 pp)"), ("crop_other10", "Other crops (per 10 pp)")],
}
RENT_ROWS = []
LAB = {v: lab for b in RENT_BLOCKS.values() for v, lab in b}


def rent_frame() -> pd.DataFrame:
    d = pd.read_csv(PARCELS)
    d["park_share10"] = d.park_share / 10
    d["ln_km_park"] = np.log(d.km_park)
    d["ln_density"], d["ln_dist_road"], d["ln_dist_kigali"] = np.log(d.density), np.log(d.dist_road), np.log(d.dist_kigali)
    d["urban10"], d["services10"], d["secondary10"] = d.urban / 10, d.services_sh / 10, d.secondary / 10
    d["elev100"], d["rain100"] = d.elev / 100, d.rain / 100
    for k, v in (("head_primary", 1), ("head_secondary", 2), ("head_tertiary", 3)):
        d[k] = (d.head_educ == v).astype(float).where(d.head_educ.notna())
    d["head_age10"] = d.head_age / 10
    for k in ("bananas", "export", "horticulture", "other"):
        d[f"crop_{k}10"] = d[f"crop_{k}"] / 10
    feats = [v for b in RENT_BLOCKS.values() for v, _ in b]
    d = d.dropna(subset=["ln_rent_ha"] + feats).reset_index(drop=True)
    return d


def rent_record(spec, est, n, g, label=""):
    for t in est.index:
        RENT_ROWS.append({"method": "OLS", "spec": spec, "term": t, "coef": est.loc[t, "coef"], "se": est.loc[t, "se"],
                          "p": est.loc[t, "p_wcb"], "obs": n, "clusters": g, "note": label})


def section_rent_drivers():
    """ln rent per ha (2014 RWF) of rented parcels, EICV 2011, 2014, 2017, 27 districts outside Kigali.
      OLS  (1) park proximity, density and market access, agro-climate; (2) + district labour and schooling; (3) + parcel,
           household and crop mix; (4) parcel, household and crop mix with district FE (district features dropped: with
           district FE they would move only through the interpolation between Censuses). Round FE in all; standard errors clustered by district (27), wild cluster
           restricted bootstrap p-values for every term.
      Double lasso  park_share10 and ln_km_park: lasso (5-fold CV) of the outcome and of each park term on every other feature
           and round dummies; OLS on the park terms plus the union of selected features (Belloni, Chernozhukov, Hansen 2014).
      Gradient boosting  HistGradientBoostingRegressor on all features + round, 5-fold cross-validation with districts held
           out (GroupKFold, so district features must predict rent in districts the model has not seen) and, for comparison,
           with parcels split at random. Importance of a block = drop in held-out R^2 when the block's columns are permuted
           together (mean of 10 permutations)."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import LassoCV
    from sklearn.model_selection import GroupKFold, KFold
    from sklearn.preprocessing import StandardScaler
    d = rent_frame()
    print(f"[rent] analysis sample: {len(d):,} parcels, {d.district_id.nunique()} districts, {d.household_id.nunique():,} households")
    loc = [v for b in ("Park proximity", "Density and market access", "Agro-climate") for v, _ in RENT_BLOCKS[b]]
    econ = [v for v, _ in RENT_BLOCKS["District labour and schooling"]]
    micro = [v for b in ("Parcel", "Household", "Crop mix") for v, _ in RENT_BLOCKS[b]]
    specs = {"(1)": (loc, ["round"]), "(2)": (loc + econ, ["round"]), "(3)": (loc + econ + micro, ["round"]),
             "(4)": (micro, ["round", "district_id"])}
    for spec, (xs, fes) in specs.items():
        est, n, g = fe_ols(d, "ln_rent_ha", xs, fes, "district_id")
        rent_record(spec, est, n, g, "+".join(fes))
        print(f"[rent] OLS {spec}: park_share10 {est.loc['park_share10','coef'] if 'park_share10' in est.index else np.nan:+.3f}, "
              f"ln_km_park {est.loc['ln_km_park','coef'] if 'ln_km_park' in est.index else np.nan:+.3f}")
    # R2 of the OLS columns (within round FE): fit by numpy
    for spec, (xs, fes) in specs.items():
        X = pd.get_dummies(d[fes].astype(str), drop_first=True, dtype=float).join(d[xs]).assign(const=1.0)
        b = np.linalg.lstsq(X.values, d.ln_rent_ha.values, rcond=None)[0]
        r2 = 1 - ((d.ln_rent_ha - X.values @ b) ** 2).sum() / ((d.ln_rent_ha - d.ln_rent_ha.mean()) ** 2).sum()
        RENT_ROWS.append({"method": "OLS", "spec": spec, "term": "r2", "coef": r2})

    # ---- post-double-selection lasso for the park terms
    feats = loc + econ + micro
    R = pd.get_dummies(d["round"].astype(str), prefix="r", drop_first=True, dtype=float)
    for focal in ("park_share10", "ln_km_park"):
        others = [f for f in feats if f != focal]
        Z = pd.concat([d[others], R], axis=1)
        Zs = StandardScaler().fit_transform(Z)
        sel = set()
        for target in (d.ln_rent_ha, d[focal]):
            las = LassoCV(cv=5, random_state=0, n_jobs=-1).fit(Zs, target)
            sel |= {c for c, b in zip(Z.columns, las.coef_) if abs(b) > 1e-8}
        ctrl = sorted(c for c in sel if c in others)
        est, n, g = fe_ols(d, "ln_rent_ha", [focal] + ctrl, ["round"], "district_id", test=[focal])
        RENT_ROWS.append({"method": "Double lasso", "spec": focal, "term": focal, "coef": est.loc[focal, "coef"],
                          "se": est.loc[focal, "se"], "p": est.loc[focal, "p_wcb"], "obs": n, "clusters": g,
                          "note": f"{len(ctrl)} controls selected: " + ", ".join(ctrl)})
        print(f"[rent] double lasso {focal}: {est.loc[focal, 'coef']:+.3f} (se {est.loc[focal, 'se']:.3f}, p {est.loc[focal, 'p_wcb']:.3f}); "
              f"{len(ctrl)} controls")

    # ---- gradient boosting, held-out R2 and grouped permutation importance
    X = pd.concat([d[feats], d["round"]], axis=1)
    y = d.ln_rent_ha.values
    blocks = {**{b: [v for v, _ in vs] for b, vs in RENT_BLOCKS.items()}, "Survey round": ["round"]}
    rng = np.random.default_rng(0)
    for cv_name, splits in (("districts held out", list(GroupKFold(5).split(X, y, d.district_id))),
                            ("random parcels", list(KFold(5, shuffle=True, random_state=0).split(X)))):
        r2s, imp = [], {b: [] for b in blocks}
        for tr, te in splits:
            m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40,
                                              l2_regularization=1.0, random_state=0).fit(X.iloc[tr], y[tr])
            yte = y[te]; base = 1 - ((yte - m.predict(X.iloc[te])) ** 2).sum() / ((yte - yte.mean()) ** 2).sum()
            r2s.append(base)
            for b, cols in blocks.items():
                drops = []
                for _ in range(10):
                    Xp = X.iloc[te].copy()
                    perm = rng.permutation(len(Xp))
                    Xp[cols] = Xp[cols].values[perm]
                    r2p = 1 - ((yte - m.predict(Xp)) ** 2).sum() / ((yte - yte.mean()) ** 2).sum()
                    drops.append(base - r2p)
                imp[b].append(np.mean(drops))
        RENT_ROWS.append({"method": "Gradient boosting", "spec": cv_name, "term": "r2", "coef": np.mean(r2s), "se": np.std(r2s)})
        for b in blocks:
            RENT_ROWS.append({"method": "Gradient boosting", "spec": cv_name, "term": b, "coef": np.mean(imp[b]), "se": np.std(imp[b])})
        print(f"[rent] boosting, {cv_name}: R2 {np.mean(r2s):.3f}; importance " +
              ", ".join(f"{b} {np.mean(v):.3f}" for b, v in sorted(imp.items(), key=lambda kv: -np.mean(kv[1]))))
    out = P.TABLES_REG / "district_rent_drivers.csv"
    pd.DataFrame(RENT_ROWS).to_csv(out, index=False)
    print(f"[rent] -> {out}")
    tex_rent_drivers(d)


def _star(p):
    return "" if pd.isna(p) else "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else ""


def _num(v, d=3):
    return "" if pd.isna(v) else ("$-$" if v < 0 and round(abs(v), d) != 0 else "") + f"{abs(v):,.{d}f}"


def tex_rent_drivers(d):
    """docs/rent_drivers_tables.tex: OLS blocks (Table 1), double lasso (Table 2), gradient boosting (Table 3)."""
    r = pd.DataFrame(RENT_ROWS)
    o = r[r.method == "OLS"]
    specs = ["(1)", "(2)", "(3)", "(4)"]
    lines = []
    for block, vs in RENT_BLOCKS.items():
        lines.append(rf"\multicolumn{{5}}{{l}}{{\textit{{{block}}}}} \\")
        for v, lab in vs:
            cells = []
            for sp in specs:
                x = o[(o.spec == sp) & (o.term == v)]
                cells.append(("", "") if x.empty else (f"{_num(x.coef.iloc[0])}$^{{{_star(x.p.iloc[0])}}}$", f"({_num(x.se.iloc[0])})"))
            lines += [rf"\quad {lab} & " + " & ".join(c[0] for c in cells) + r" \\", " & " + " & ".join(c[1] for c in cells) + r" \\"]
        lines.append(r"\addlinespace")
    n = [o[o.spec == sp].obs.dropna().iloc[0] for sp in specs]
    r2 = [o[(o.spec == sp) & (o.term == "r2")].coef.iloc[0] for sp in specs]
    foot = [r"Round FE & Yes & Yes & Yes & Yes \\", r"District FE & No & No & No & Yes \\",
            "R$^2$ & " + " & ".join(f"{v:.3f}" for v in r2) + r" \\", "Parcels & " + " & ".join(f"{int(v):,}" for v in n) + r" \\",
            r"District clusters & 27 & 27 & 27 & 27 \\"]
    note = (r"OLS. Outcome: log annual rent per hectare of a rented parcel, 2014 RWF. Sample: every parcel with rent paid in EICV "
            r"2011, 2014 and 2017 outside Kigali City (rent per hectare trimmed at the 1st and 99th percentile of each round). "
            r"District features are Census sector values aggregated to the district (population-weighted) and interpolated to "
            r"the survey year; park proximity uses the parks' actual boundaries (2011 and 2014 without Gishwati--Mukura). Crop "
            r"shares are the household's harvest value across all its parcels (staples omitted); head's education: none omitted. "
            r"A coefficient $\times 100$ is roughly the \% difference in rent per hectare. District features vary across 27 "
            r"districts only. Standard errors clustered by district in parentheses; stars follow wild cluster restricted bootstrap "
            r"p-values (Webb weights, 9,999 draws): *** $p<0.01$, ** $p<0.05$, * $p<0.1$.")
    t1 = _wrap("What Predicts Land Rent per Hectare: OLS", "tab:rent_ols", 4,
               [r" & (1) & (2) & (3) & (4) \\"], lines, foot, note)
    dl = r[r.method == "Double lasso"]
    l2 = []
    for v, lab in (("park_share10", "Residents in sectors touching a park (per 10 pp)"), ("ln_km_park", "Log distance to nearest park")):
        x = dl[dl.term == v].iloc[0]
        l2 += [rf"{lab} & {_num(x.coef)}$^{{{_star(x.p)}}}$ & ({_num(x.se)}) & [{x.p:.3f}] & {int(x.note.split()[0])} \\"]
    note2 = (r"Post-double-selection lasso (Belloni, Chernozhukov and Hansen 2014). For each park term, a lasso (5-fold "
             r"cross-validated penalty, standardised features) of log rent per hectare and a lasso of the park term on every "
             r"other feature of Table 1 and round dummies; then OLS of log rent on the park term, the union of selected features "
             r"and round fixed effects. Standard errors clustered by district (27); p-value: wild cluster restricted bootstrap. "
             r"Selected controls -- " + "; ".join(
                 f"for {LAB[t]}: " + ", ".join(LAB.get(c, c) for c in dl[dl.term == t].note.iloc[0].split(': ', 1)[1].split(', '))
                 for t in ("park_share10", "ln_km_park")) + ".")
    t2 = _wrap("Park Proximity and Land Rent: Double-Lasso Estimates", "tab:rent_lasso", 4,
               [r" & Coefficient & SE & p-value & Controls \\"], l2, [], note2)
    gb = r[r.method == "Gradient boosting"]
    blocks = [b for b in list(RENT_BLOCKS) + ["Survey round"]]
    order = sorted(blocks, key=lambda b: -gb[(gb.spec == "districts held out") & (gb.term == b)].coef.iloc[0])
    l3 = []
    for b in order:
        c = [gb[(gb.spec == sp) & (gb.term == b)].iloc[0] for sp in ("districts held out", "random parcels")]
        l3.append(rf"{b} & {_num(c[0].coef)} & ({_num(c[0].se)}) & {_num(c[1].coef)} & ({_num(c[1].se)}) \\")
    rr = [gb[(gb.spec == sp) & (gb.term == "r2")].iloc[0] for sp in ("districts held out", "random parcels")]
    foot3 = [rf"Held-out R$^2$ & {_num(rr[0].coef)} & ({_num(rr[0].se)}) & {_num(rr[1].coef)} & ({_num(rr[1].se)}) \\",
             rf"Parcels & \multicolumn{{2}}{{c}}{{{len(d):,}}} & \multicolumn{{2}}{{c}}{{{len(d):,}}} \\"]
    note3 = (r"Gradient-boosted trees (scikit-learn HistGradientBoostingRegressor: 400 iterations, learning rate 0.05, 31 leaves, "
             r"at least 40 parcels per leaf) on every feature of Table 1 and the survey round. Five-fold cross-validation: in "
             r"columns 1--2 whole districts are held out, so district features must predict rent in districts the model has not "
             r"seen; in columns 3--4 parcels are split at random. Importance of a block = fall in held-out R$^2$ when the block's "
             r"columns are permuted together (mean over 10 permutations and 5 folds; standard deviation across folds in "
             r"parentheses). Importance measures prediction, not causation: correlated blocks share credit.")
    t3 = _wrap("What Predicts Land Rent per Hectare: Gradient Boosting", "tab:rent_gb", 4,
               [r" & \multicolumn{2}{c}{Districts held out} & \multicolumn{2}{c}{Parcels at random} \\",
                r"Block & $\Delta R^2$ & (SD) & $\Delta R^2$ & (SD) \\"], l3, foot3, note3)
    tex = "\n".join([r"\documentclass[11pt]{article}", r"\usepackage[margin=0.7in]{geometry}",
                     r"\usepackage{booktabs,float,amsmath,adjustbox}", r"\usepackage[font=small,labelfont=bf]{caption}",
                     r"\begin{document}", t1, r"\clearpage", t2, t3, r"\end{document}"])
    path = ROOT / "docs" / "rent_drivers_tables.tex"
    path.write_text(tex)
    print(f"[rent] -> {path}")


def _wrap(caption, label, ncols, header, lines, foot, note):
    return "\n".join([r"\begin{table}[H]", r"\centering\footnotesize\setlength{\tabcolsep}{4pt}", rf"\caption{{{caption}}}",
                      rf"\label{{{label}}}", r"\begin{adjustbox}{max width=\textwidth, max totalheight=0.82\textheight}",
                      rf"\begin{{tabular}}{{l{'c' * ncols}}}", r"\toprule", *header, r"\midrule", *lines,
                      *([r"\midrule", *foot] if foot else []), r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
                      r"\begin{minipage}{0.97\textwidth}\scriptsize", rf"\textit{{Notes:}} {note}", r"\end{minipage}", r"\end{table}"])


SECTIONS = {"rent_rounds": section_rent_rounds, "first_last": section_first_last, "by_park": section_by_park,
            "parcels": section_parcels, "rent_drivers": section_rent_drivers}


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", nargs="+", choices=list(SECTIONS))
    a.add_argument("--list", action="store_true")
    args = a.parse_args(argv)
    if args.list:
        print("\n".join(SECTIONS)); return 0
    for k in args.only or SECTIONS:
        SECTIONS[k]()
    P.TABLES_REG.mkdir(parents=True, exist_ok=True)
    if ROWS:                                                  # only the district-panel sections fill ROWS
        out = P.TABLES_REG / "district_land_values.csv"
        pd.DataFrame(ROWS).to_csv(out, index=False)
        print(f"[district-land] -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
