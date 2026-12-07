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
  rent_drivers   what predicts ln rent per ha across parcels of the same district, EICV 2014 (nominal RWF): OLS with
                 district FE in blocks (parcel, household, crop mix, market access) and gradient boosting on district-demeaned
                 rent with grouped permutation importance -> district_rent_drivers.csv, docs/rent_drivers_tables.tex. EICV has
                 no sub-district geography, so park proximity cannot enter this model (see section_rent_drivers)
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
# parcel module per round: file, rent paid over 12 months (RWF), surface area (ares), irrigated, erosion protection,
# how the parcel was obtained (6 share cropped, 7 leased)
PARCEL_FILES = {
    2011: ("EICV_EICV3_s08c_parcels_clean.dta", "eicv_cost_renting_2011", "eicv_surface_area_2006_2011",
           "eicv_irrigation_use_2011", "eicv_erosion_protection_11_2011", "eicv_land_acquired_2011"),
    2014: ("EICV_EICV4_CS_s7c_parcels_clean.dta", "eicv_cost_renting_months_2014", "eicv_surface_area",
           "eicv_irrigated_growing_2014", "eicv_protected_erosion_2014", "eicv_land_obtained_2014"),
    2017: ("EICV_EICV5_CS_s7c_parcels_clean.dta", "eicv_cost_renting_2017", "eicv_surface_area",
           "eicv_irrigated_time_growing_2017", "eicv_erosion_protection_12_2017", "eicv_land_acquired_2017"),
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
      sharecrop      1 if the parcel is share cropped, 0 if leased or other (arrangement: the survey code for how it was obtained);
                     rent is what the cultivating household reports paying over 12 months in either case
      crop shares    share of the household's harvest value (%) in bananas, export crops, horticulture, other; staples omitted
                     (household-crop-value.csv, all of the household's parcels)
      household      head's education, sex, age; household size; % of adults with secondary schooling
      district       Census features of the district interpolated to the survey year (district_features)"""
    parts = []
    for y, (f, rent, area, irr, ero, arr) in PARCEL_FILES.items():
        d, _ = pyreadstat.read_dta(str(EICV_INT / f), usecols=["eicv_district", "eicv_urban", "eicv_cluster", "eicv_household_id",
                                                               "eicv_household_weight", rent, area, irr, ero, arr])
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
                                   "arrangement": d[arr], "sharecrop": (d[arr] == 6).astype(float),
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


# ---- within-district drivers of parcel rent, EICV 2014 cross-section ----------------------------------------------------
# EICV releases no geography below the district (sector, cell and village are withheld), so park proximity, density and
# every other location feature are constant within a district and cannot be told apart from the district fixed effect.
# The model therefore asks only what predicts rent across parcels of the same district. One round (2014), nominal RWF,
# so no price deflator enters.
RENT_YEAR = 2014
EICV_ACCESS = EICV_INT / "EICV_EICV4_CS_s5e_access_to_services_clean.dta"
ACCESS_SERVICES = {2: "food", 4: "transport", 5: "road"}   # eicv_id_basic_service codes, EICV4 section 5E

# Features, by block. Units chosen so OLS coefficients read directly: x 100 = % change in rent per ha per unit.
RENT_BLOCKS = {
    "Parcel": [("sharecrop", "Share cropped (base: leased)"), ("ln_area", "Log parcel area (ha)"), ("irrigated", "Irrigated"), ("erosion", "Protected from erosion"),
               ("urban_parcel", "Household in urban area")],
    "Household": [("head_primary", "Head: primary"), ("head_secondary", "Head: secondary"), ("head_tertiary", "Head: tertiary"),
                  ("head_female", "Head female"), ("head_age10", "Head age (per 10 years)"), ("hh_size", "Household size")],
    "Crop mix": [("crop_bananas10", "Bananas (per 10 pp of harvest value)"), ("crop_export10", "Export crops (per 10 pp)"),
                 ("crop_horticulture10", "Horticulture (per 10 pp)"), ("crop_other10", "Other crops (per 10 pp)")],
    "Market access": [("ln_min_food", "Log minutes to nearest food market"),
                      ("ln_min_transport", "Log minutes to nearest public transport stage"),
                      ("ln_min_road", "Log minutes to nearest all-weather road")],
}
RENT_ROWS = []
LAB = {v: lab for b in RENT_BLOCKS.values() for v, lab in b}


def household_access() -> pd.DataFrame:
    """Per household (EICV 2014): self-reported travel time (hours x 60 + minutes) to the nearest food market/shop, public
    transport stage and all-weather road, as ln(1 + minutes). The market for selling farm produce is left out: answered by
    only 40% of households."""
    a, _ = pyreadstat.read_dta(str(EICV_ACCESS), apply_value_formats=False,
                               usecols=["eicv_household_id", "eicv_id_basic_service", "eicv_time_arrive_hours",
                                        "eicv_time_arrive_minutes"])
    a = a[a.eicv_id_basic_service.isin(ACCESS_SERVICES)].copy()
    h, m = (pd.to_numeric(a[c], errors="coerce") for c in ("eicv_time_arrive_hours", "eicv_time_arrive_minutes"))
    a["minutes"] = (h.fillna(0) * 60 + m.fillna(0)).where(h.notna() | m.notna())
    w = a.pivot_table(index="eicv_household_id", columns="eicv_id_basic_service", values="minutes", aggfunc="first")
    w.columns = [f"min_{ACCESS_SERVICES[c]}" for c in w.columns]
    for c in list(w.columns):
        w[f"ln_{c}"] = np.log1p(w[c])
    return w.reset_index().rename(columns={"eicv_household_id": "household_id"})


def rent_frame() -> pd.DataFrame:
    """Rented parcels of EICV 2014 with every feature of RENT_BLOCKS; rent in nominal 2014 RWF (deflator 1)."""
    d = pd.read_csv(PARCELS)
    d = d[d["round"] == RENT_YEAR].merge(household_access(), on="household_id", how="left", validate="m:1")
    for k, v in (("head_primary", 1), ("head_secondary", 2), ("head_tertiary", 3)):
        d[k] = (d.head_educ == v).astype(float).where(d.head_educ.notna())
    d["head_age10"] = d.head_age / 10
    for k in ("bananas", "export", "horticulture", "other"):
        d[f"crop_{k}10"] = d[f"crop_{k}"] / 10
    feats = [v for b in RENT_BLOCKS.values() for v, _ in b]
    return d.dropna(subset=["ln_rent_ha"] + feats).reset_index(drop=True)


def _within_r2(d, y, xs, fe):
    """R^2 of y on xs after removing fe means from both (the share of within-fe variation the features explain)."""
    Z = d[[y] + xs] - d.groupby(fe)[[y] + xs].transform("mean")
    Y, X = Z[y].values, Z[xs].values
    b = np.linalg.lstsq(X, Y, rcond=None)[0]
    return 1 - ((Y - X @ b) ** 2).sum() / (Y ** 2).sum()


def section_rent_drivers():
    """ln rent per ha (nominal RWF) of rented parcels, EICV 2014, 27 districts outside Kigali.
      OLS  district FE in every column; (1) parcel; (2) + household; (3) + crop mix; (4) + market access. Standard errors
           clustered by EICV cluster (enumeration area, the survey's primary sampling unit), wild cluster restricted
           bootstrap p-values. Within-district R^2 = share of the variation around district means the features explain.
      Gradient boosting  HistGradientBoostingRegressor on the district-demeaned outcome and every feature; 5-fold
           cross-validation with whole enumeration areas held out (GroupKFold), so no village is in both train and test.
           Importance of a block = drop in held-out R^2 when its columns are permuted together (mean of 10 permutations)."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import GroupKFold
    d = rent_frame()
    print(f"[rent] {RENT_YEAR} sample: {len(d):,} parcels, {d.household_id.nunique():,} households, "
          f"{d.cluster.nunique()} enumeration areas, {d.district_id.nunique()} districts")
    cols, specs = [], {}
    for i, b in enumerate(RENT_BLOCKS, 1):
        cols += [v for v, _ in RENT_BLOCKS[b]]
        specs[f"({i})"] = list(cols)
    for spec, xs in specs.items():
        est, n, g = fe_ols(d, "ln_rent_ha", xs, ["district_id"], "cluster")
        for t in est.index:
            RENT_ROWS.append({"method": "OLS", "spec": spec, "term": t, "coef": est.loc[t, "coef"], "se": est.loc[t, "se"],
                              "p": est.loc[t, "p_wcb"], "obs": n, "clusters": g})
        RENT_ROWS.append({"method": "OLS", "spec": spec, "term": "r2_within",
                          "coef": _within_r2(d, "ln_rent_ha", xs, "district_id")})
        print(f"[rent] OLS {spec}: n {n:,}, clusters {g}, within R2 {RENT_ROWS[-1]['coef']:.3f}")

    # ---- gradient boosting on within-district rent
    feats = [v for b in RENT_BLOCKS.values() for v, _ in b]
    X = d[feats]
    y = (d.ln_rent_ha - d.groupby("district_id").ln_rent_ha.transform("mean")).values
    blocks = {b: [v for v, _ in vs] for b, vs in RENT_BLOCKS.items()}
    rng = np.random.default_rng(0)
    r2s, imp = [], {b: [] for b in blocks}
    for tr, te in GroupKFold(5).split(X, y, d.cluster):
        m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40,
                                          l2_regularization=1.0, random_state=0).fit(X.iloc[tr], y[tr])
        yte = y[te]
        r2 = lambda Z: 1 - ((yte - m.predict(Z)) ** 2).sum() / ((yte - yte.mean()) ** 2).sum()
        base = r2(X.iloc[te]); r2s.append(base)
        for b, bc in blocks.items():
            drops = []
            for _ in range(10):
                Xp = X.iloc[te].copy()
                Xp[bc] = Xp[bc].values[rng.permutation(len(Xp))]
                drops.append(base - r2(Xp))
            imp[b].append(np.mean(drops))
    RENT_ROWS.append({"method": "Gradient boosting", "spec": "EAs held out", "term": "r2", "coef": np.mean(r2s), "se": np.std(r2s)})
    for b in blocks:
        RENT_ROWS.append({"method": "Gradient boosting", "spec": "EAs held out", "term": b, "coef": np.mean(imp[b]), "se": np.std(imp[b])})
    print(f"[rent] boosting: held-out R2 {np.mean(r2s):.3f}; importance " +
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
    """docs/rent_drivers_tables.tex: OLS with district FE (Table 1), gradient-boosting importance (Table 2)."""
    r = pd.DataFrame(RENT_ROWS)
    o = r[r.method == "OLS"]
    specs = sorted(o.spec.unique())
    k = len(specs)
    lines = []
    for block, vs in RENT_BLOCKS.items():
        lines.append(rf"\multicolumn{{{k + 1}}}{{l}}{{\textit{{{block}}}}} \\")
        for v, lab in vs:
            cells = []
            for sp in specs:
                x = o[(o.spec == sp) & (o.term == v)]
                cells.append(("", "") if x.empty else (f"{_num(x.coef.iloc[0])}$^{{{_star(x.p.iloc[0])}}}$", f"({_num(x.se.iloc[0])})"))
            lines += [rf"\quad {lab} & " + " & ".join(c[0] for c in cells) + r" \\", " & " + " & ".join(c[1] for c in cells) + r" \\"]
        lines.append(r"\addlinespace")
    n = [o[o.spec == sp].obs.dropna().iloc[0] for sp in specs]
    g = [o[o.spec == sp].clusters.dropna().iloc[0] for sp in specs]
    r2 = [o[(o.spec == sp) & (o.term == "r2_within")].coef.iloc[0] for sp in specs]
    foot = [r"District FE & " + " & ".join(["Yes"] * k) + r" \\",
            r"Within-district R$^2$ & " + " & ".join(f"{v:.3f}" for v in r2) + r" \\",
            "Parcels & " + " & ".join(f"{int(v):,}" for v in n) + r" \\",
            "Enumeration areas (clusters) & " + " & ".join(f"{int(v):,}" for v in g) + r" \\"]
    note = (rf"OLS with district fixed effects. Outcome: log annual rent per hectare of a rented parcel, nominal RWF, EICV "
            rf"{RENT_YEAR} (one survey round, so no price deflator). Sample: every parcel with rent paid, outside Kigali City, "
            r"rent per hectare trimmed at the 1st and 99th percentiles; parcels with any feature missing dropped. Rent is what the "
            r"cultivating household reports paying over 12 months, for leased and share-cropped parcels alike (every parcel "
            r"with rent paid is one or the other). EICV releases "
            r"no geography below the district, so park proximity and other location features are absorbed by the district "
            r"fixed effect; coefficients compare parcels within the same district. Crop shares: the household's harvest value "
            r"across all its parcels (staples omitted). Head's education: none omitted. Market access: the household's reported "
            r"travel time, $\ln(1+\text{minutes})$. A coefficient $\times 100$ is roughly the \% difference in rent per hectare. "
            r"Within-district R$^2$: share of the variation around district means explained by the features. Standard errors "
            r"clustered by enumeration area (the survey's primary sampling unit) in parentheses; stars follow wild cluster "
            r"restricted bootstrap p-values (Webb weights, 9,999 draws): *** $p<0.01$, ** $p<0.05$, * $p<0.1$.")
    t1 = _wrap(rf"What Predicts Land Rent per Hectare within a District: OLS, EICV {RENT_YEAR}", "tab:rent_ols", k,
               [" & " + " & ".join(specs) + r" \\"], lines, foot, note)
    gb = r[r.method == "Gradient boosting"]
    order = sorted(RENT_BLOCKS, key=lambda b: -gb[gb.term == b].coef.iloc[0])
    l2 = [rf"{b} & {_num(gb[gb.term == b].coef.iloc[0])} & ({_num(gb[gb.term == b].se.iloc[0])}) \\" for b in order]
    rr = gb[gb.term == "r2"].iloc[0]
    foot2 = [rf"Held-out R$^2$ & {_num(rr.coef)} & ({_num(rr.se)}) \\", rf"Parcels & \multicolumn{{2}}{{c}}{{{len(d):,}}} \\"]
    note2 = (r"Gradient-boosted trees (scikit-learn HistGradientBoostingRegressor: 400 iterations, learning rate 0.05, 31 "
             r"leaves, at least 40 parcels per leaf) of log rent per hectare minus its district mean on every feature of "
             r"Table 1. Five-fold cross-validation with whole enumeration areas held out. Importance of a block = fall in "
             r"held-out R$^2$ when the block's columns are permuted together (mean over 10 permutations and 5 folds; standard "
             r"deviation across folds in parentheses). Importance measures prediction, not causation: correlated blocks share "
             r"credit.")
    t2 = _wrap(rf"What Predicts Land Rent per Hectare within a District: Gradient Boosting, EICV {RENT_YEAR}", "tab:rent_gb", 2,
               [r"Block & $\Delta R^2$ & (SD) \\"], l2, foot2, note2)
    tex = "\n".join([r"\documentclass[11pt]{article}", r"\usepackage[margin=0.7in]{geometry}",
                     r"\usepackage{booktabs,float,amsmath,adjustbox}", r"\usepackage[font=small,labelfont=bf]{caption}",
                     r"\begin{document}", t1, r"\clearpage", t2, r"\end{document}"])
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
