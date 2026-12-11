"""
lewis_census_cross.py -- Lewis (1954) claim C in the Census cross-sections: where modern-sector (services) work is more
plentiful, are services workers better off than farm workers?

Lewis: labour supply to the modern sector is perfectly elastic at a wage tied to the traditional (farm) income. Where
modern demand is higher, services employment is higher but the services premium over farm work is the same. A
neoclassical market with upward-sloping supply predicts a larger premium where demand is higher.

The Census records no wage in any wave. The stand-in for the wage is the housing quality of the worker's household:
  H_i = 100 x mean of four 0/1 components (brick, block or stone wall; improved floor; improved water source; private
        toilet), the crosswalk of micro-analysis/census/bar_chart_housing.py (modern roof not used). Range 0-100.
It measures household living standards, not the worker's own earnings, and it moves slowly.

Data: Census 2002, 2012, 2022 person and household microdata (Census_pooled_person.dta, Census_pooled_household.dta).
Each wave is a separate cross-section. No change-over-time terms, no COVID-period data.
Sample: residents aged 16-64 outside Kigali City whose main work is farm (ISIC A) or services (ISIC Rev. 4 G-U;
Rev. 3 divisions 50-99 in 2002). Industry and construction workers (B-F) are left out: the comparison is two-sector.
  S_i = 1 if services, 0 if farm.
  2022 counts farming as work only if mainly for the market, so 2022 farm workers are market farmers; the 2022 farm
  group is not the same population as in 2002 and 2012.

Two measures of modern demand, each in its own table:

D. Distance to the nearest national park open at the time of the Census, within its catchment. All 381 sectors in
   every wave. 2002 and 2012: nearest of the three parks open then (Volcanoes, Akagera, Nyungwe). 2022: nearest of the
   four parks, Gishwati-Mukura included (opened 2015); 95 sectors switch to the Gishwati-Mukura catchment and take
   their distance to it. Catchment and distance from census_park_regressions.py::distance_panel (cat, km).
   Bands B_bs = 1[km_s in 0-5, 5-10, ..., 25-30]; 30 km and over omitted. Bands are common to the three parks.
   D1 sector level, quantity:
       ln N^serv_s = a_p(s) + sum_b d_b B_bs + l1 ln area_s + l2 ln adults_s + e_s
       100 N^serv_s / (N^serv_s + N^farm_s) = (same right-hand side)
   D1-LO sector level, log odds of services to farm workers (the model's outcome, ln((1-lambda)/lambda)):
       ln(N^serv_s / N^farm_s) = (same right-hand side)
     2002, 2012 and 2022 with farm workers as the Census counts them (2022: market farmers only), and 2022 again with
     the estimated subsistence farmers added (farm_sub from distance_panel: n_AG_pt - n_AG, adults 20-64, while the
     Census farm count is adults 16+). In 2002 and 2012 farm_sub equals farm, so that column is 2022 only.
   D2 person level, wage proxy:
       H_i = a_p(s) + b S_i + sum_b d_b B_bs + sum_b th_b S_i B_bs + X_i'g + e_i
     th_b = services-minus-farm housing gap in band b, relative to the gap beyond 30 km. Lewis: th_b = 0 in bands
     where D1 shows more services work.

S. Sector services share (any cause; all 381 sectors outside Kigali):
       Sh_s = 100 N^serv_s / (N^serv_s + N^farm_s), centred at its wave mean, in units of 10 pp
       H_i = a_d(s) + b S_i + k Sh_s + th S_i Sh_s + X_i'g + e_i
     th = change in the services-farm housing gap per 10 pp more services work in the sector. Lewis: th = 0.
     Sh_s is computed from the full Census sample of the sector (all ages 16+), not only the regression sample.

X_i: female; age bands 16-19, 20-24, 30-34, ..., 60-64 (25-29 omitted); education none, secondary, tertiary,
not stated (primary omitted); urban residence. a_p = catchment fixed effects; a_d = district fixed effects.
Unweighted OLS on Census sample records (2002 and 2012 are flat 10% samples; 2022 weights vary 8.7-19).
Standard errors clustered by district; wild cluster restricted bootstrap p-values (Webb, 9,999 draws;
helpers/regression.py::fe_ols).

M. Native / migrant split (2012 and 2022 only: 2002 records previous residence in the pre-2006 districts).
   Migrant status of each adult 16+ (mutually exclusive):
     RECENT    moved in from another district or from abroad within the last 5 years (census_park_regressions.py::
               recent_mover; moves within a district are missed, so a lower bound)
     LIFETIME  not recent, born in another district or abroad
     NATIVE    not recent, born in the current district
   D1-M sector level, same right-hand side as D1, outcomes per 100 adults 16+ (Census-weighted):
       services workers (all), native services workers, lifetime-migrant services workers, recent-migrant services
       workers, recent in-migrants (any activity), and the services share of native farm + services workers (pp)
   D2-M person level, D2 run separately on natives, lifetime migrants and recent migrants:
       H_i = a_p(s) + b S_i + sum_b d_b B_bs + sum_b th_b S_i B_bs + X_i'g + e_i   within each migrant group
   R  robustness: D2 and S with ln adults_s added (population is itself an outcome of demand, so a bad control;
      reported next to the main columns, not instead of them).

Sections (python micro-analysis/lewis/lewis_census_cross.py --list)
  build   person extract (sample, S_i, H_i, X_i, sector) -> data/harmonized/extracts/census_lewis_persons.parquet
  reg     D1, D2, S, D1-M, D2-M, R -> output/tables/regressions/lewis_census_cross.csv
          (sector migrant counts: data/harmonized/extracts/census_lewis_sector_mig.parquet, written by build)
  tex     docs/latex/lewis_census_cross_tables.tex (AER layout; compile with pdflatex)
  slides  docs/latex/slide_tables/census_d1_slide, census_d1lo_slide, census_d1m_2012_slide, census_d1m_2022_slide
          (.tex and .pdf): D1, D1-LO and D1-M for slides, from the saved results; bands beyond 15 km estimated but
          not printed
          census_d1_full, census_d1lo_full: Tables D1 and D1-LO as in the tex section, cropped to one page for the annex
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[2]  # repository root
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "helpers"))
sys.path.insert(0, str(ROOT / "micro-analysis"))
import paths as P  # noqa: E402
import aer_tex  # noqa: E402  (stars, coefficient cells, table environments)
from regression import fe_ols  # noqa: E402
import slide_tables  # noqa: E402
import census_park_regressions as C  # noqa: E402  (classify, education_group, catchments, sector area)

CENSUS_P = P.NISR / "Census-PHC/3_Final/Census_pooled_person.dta"
CENSUS_H = P.NISR / "Census-PHC/3_Final/Census_pooled_household.dta"
EXTRACT = P.HARM_EXTRACTS / "census_lewis_persons.parquet"
SECTOR_MIG = P.HARM_EXTRACTS / "census_lewis_sector_mig.parquet"
MIG_WAVES = (2012, 2022)
MIG_GROUPS = ("NATIVE", "LIFETIME", "RECENT")
RESULTS = P.TABLES_REG / "lewis_census_cross.csv"
TEX = P.REPO_LATEX / "lewis_census_cross_tables.tex"

WAVES = (2002, 2012, 2022)
KIGALI = {11, 12, 13}
BANDS = C.DIST_BANDS                         # (0,5) ... (25,30); 30 km+ omitted
HOUSING = {                                  # component: (variable stem, {wave: codes counted as 1}, {wave: codes = missing})
    "wall_brick": ("wall_material", {2002: [3, 4, 5, 6, 7], 2012: [3, 5, 6, 7, 8], 2022: [3, 4, 6, 7, 8, 9, 10, 11, 12]},
                   {2002: [99], 2012: [0], 2022: [99]}),
    "improved_floor": ("floor_material", {2002: [2, 3, 4, 5], 2012: [2, 3, 4, 5], 2022: [3, 4, 5, 6, 7, 8]},
                       {2002: [9], 2022: [10]}),
    "improved_water": ("water_source", {2002: [1, 2, 3, 4], 2012: [1, 2, 3, 4], 2022: [1, 2, 3, 4, 5, 6]}, {2002: [99]}),
    "private_toilet": ("toilet_facility", {2002: [1, 2], 2012: [1, 2], 2022: [1, 3, 5]}, {2002: [9]}),
}
PERSON_COLS = ["census_year", "census_sector", "census_district", "census_household_id", "census_age", "census_sex",
               "census_urban", "census_industry_isic3_2002", "census_isic_section_2012", "census_isic_section_2022",
               "census_ever_attended_school_2002", "census_education_grouped_2002", "census_school_attendance_2012",
               "census_education_level_2012", "census_school_attendance_2022", "census_education_level_2022",
               "census_weight", "census_previous_residence_2012", "census_residence_duration_2012",
               "census_previous_in_rwanda_2022", "census_previous_district_2022", "census_residence_duration_2022",
               "census_birth_place_2012", "census_born_in_rwanda_2022", "census_birth_district_2022"]
AGE_EDGES = [16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65]
AGE_LABELS = ["16-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]
X_COLS = ["female", "urban"] + [f"age_{a}" for a in AGE_LABELS if a != "25-29"] + \
         [f"edu_{e}" for e in ("none", "secondary", "tertiary", "not_stated")]
ROWS = []


def log(msg):
    print(f"[lewis-census] {msg}", flush=True)


# ---------------------------------------------------------------- build
def housing() -> pd.DataFrame:
    cols = ["census_year", "census_household_id"] + [f"census_{v}_{y}" for v, _, _ in HOUSING.values() for y in WAVES]
    h, _ = pyreadstat.read_dta(str(CENSUS_H), usecols=cols)
    out = h[["census_year", "census_household_id"]].copy()
    for k, (v, yes, na) in HOUSING.items():
        out[k] = np.nan
        for y in WAVES:
            m = h.census_year == y
            x = h.loc[m, f"census_{v}_{y}"]
            val = x.isin(yes[y]).astype(float).where(x.notna() & ~x.isin(na.get(y, [])))
            out.loc[m, k] = val
    out["H"] = 100 * out[list(HOUSING)].mean(axis=1, skipna=False)    # missing if any component is missing
    for y in WAVES:
        m = out.census_year == y
        log(f"housing {y}: {m.sum():,} households, index missing {out.loc[m, 'H'].isna().mean():.1%}, "
            f"mean {out.loc[m, 'H'].mean():.1f}; components " +
            ", ".join(f"{k} {out.loc[m, k].mean():.2f}" for k in HOUSING))
    return out


def section_build():
    parts = []
    for chunk, _ in pyreadstat.read_file_in_chunks(pyreadstat.read_dta, str(CENSUS_P), chunksize=500_000, usecols=PERSON_COLS):
        parts.append(chunk[chunk.census_year.isin(WAVES) & (chunk.census_age >= 16) & ~chunk.census_district.isin(KIGALI)])
    d = pd.concat(parts, ignore_index=True)
    d = d.join(C.classify(d))
    d["sid"], d["wave"] = d.census_sector.astype(int), d.census_year.astype(int)
    d["district_id"] = d.census_district.astype(int)
    d["mig"] = migrant_status(d)
    sector_migrants(d)

    # Sector services share of farm + services workers, all adults 16+ (before the 16-64 restriction).
    sh = d.groupby(["sid", "wave"]).agg(n_serv=("services", "sum"), n_farm=("farm", "sum")).reset_index()
    sh["Sh"] = 100 * sh.n_serv / (sh.n_serv + sh.n_farm)

    d = d[(d.census_age <= 64) & ((d.services == 1) | (d.farm == 1))].copy()
    d["S"] = d.services.astype(float)
    d["female"] = (d.census_sex == 2).astype(float)
    d["urban"] = (d.census_urban == 1).astype(float)
    band = pd.cut(d.census_age, AGE_EDGES, right=False, labels=AGE_LABELS)
    for a in AGE_LABELS:
        if a != "25-29":
            d[f"age_{a}"] = (band == a).astype(float)
    edu = C.education_group(d)
    for e in ("none", "secondary", "tertiary", "not stated"):
        d[f"edu_{e.replace(' ', '_')}"] = (edu == e).astype(float)
    hh = housing()
    d = d.merge(hh[["census_year", "census_household_id", "H"]], on=["census_year", "census_household_id"],
                how="left", validate="m:1")
    d = d.merge(sh[["sid", "wave", "Sh"]], on=["sid", "wave"], how="left", validate="m:1")
    keep = ["wave", "sid", "district_id", "census_household_id", "S", "H", "Sh", "mig"] + X_COLS
    for y in WAVES:
        m = d.wave == y
        log(f"{y}: {m.sum():,} farm + services workers 16-64 ({d.loc[m, 'S'].mean():.1%} services); "
            f"no housing index (collective quarters or missing component): {d.loc[m, 'H'].isna().sum():,}")
    EXTRACT.parent.mkdir(parents=True, exist_ok=True)
    P.check_writable(EXTRACT)
    d[keep].to_parquet(EXTRACT, index=False)
    log(f"-> {EXTRACT}")


def migrant_status(d: pd.DataFrame) -> pd.Series:
    """NATIVE / LIFETIME / RECENT for 2012 and 2022 (see the docstring); NaN in 2002 and where birthplace is unknown.
    Birthplace: 2012 census_birth_place_2012 (districts 11-57, countries 301+); 2022 census_born_in_rwanda_2022 and
    census_birth_district_2022."""
    rec = C.recent_mover(d).eq(1)
    yr, dist = d.census_year, d.census_district
    bp = d.census_birth_place_2012
    bd = d.census_birth_district_2022
    ab22 = d.census_born_in_rwanda_2022.eq(2)
    known = np.where(yr == 2012, bp.between(11, 57) | (bp >= 301), ab22 | bd.between(11, 57))
    born_else = np.where(yr == 2012, (bp >= 301) | (bp.between(11, 57) & bp.ne(dist)),
                         ab22 | (bd.between(11, 57) & bd.ne(dist)))
    out = np.select([rec, known & born_else, known], ["RECENT", "LIFETIME", "NATIVE"], "")
    out = pd.Series(out, index=d.index).replace("", np.nan)
    out[~yr.isin(MIG_WAVES)] = np.nan
    for y in MIG_WAVES:
        m = yr == y
        sh = out[m].value_counts(normalize=True, dropna=False)
        log(f"migrant status {y}, adults 16+: " + ", ".join(f"{k} {v:.3f}" for k, v in sh.items()))
    return out


def sector_migrants(d: pd.DataFrame):
    """Sector x wave (2012, 2022) counts per 100 adults 16+, Census-weighted, from all adults 16+ outside Kigali."""
    q = d[d.wave.isin(MIG_WAVES)]
    w = q.census_weight
    g = pd.DataFrame({"sid": q.sid, "wave": q.wave, "adults": w, "serv": w * q.services})
    for k in MIG_GROUPS:
        g[f"serv_{k}"] = w * q.services * (q.mig == k)
    g["recent"] = w * (q.mig == "RECENT")
    g["farm_NATIVE"] = w * q.farm * (q.mig == "NATIVE")
    s = g.groupby(["sid", "wave"]).sum().reset_index()
    out = s[["sid", "wave"]].copy()
    for c in ["serv"] + [f"serv_{k}" for k in MIG_GROUPS] + ["recent"]:
        out[f"{c}_p100"] = 100 * s[c] / s.adults
    out["nat_share"] = 100 * s.serv_NATIVE / (s.serv_NATIVE + s.farm_NATIVE)
    P.check_writable(SECTOR_MIG)
    out.to_parquet(SECTOR_MIG, index=False)
    log(f"-> {SECTOR_MIG}: " + "; ".join(f"{y} means " + ", ".join(f"{c} {out.loc[out.wave == y, c].mean():.2f}"
                                        for c in out.columns[2:]) for y in MIG_WAVES))


# ---------------------------------------------------------------- regressions
def catchment_frame() -> pd.DataFrame:
    """Sector x wave: catchment, km to its park, distance bands, log area, log adults, sector services workers."""
    d = C.distance_panel()
    # cat/km are wave-specific: three pre-2015 parks in 2002 and 2012, four parks in 2022. No sectors dropped.
    d = d[["sid", "wave", "district_id", "cat", "km", "log_area", "log_adults", "services", "farm", "farm_sub"]]
    for lo, hi in BANDS:
        d[f"B{lo}_{hi}"] = ((d.km >= lo) & (d.km < hi)).astype(float)
    d["ln_serv"] = np.log(d.services)
    d["serv_share"] = 100 * d.services / (d.services + d.farm)
    # Log odds of services to farm workers. lo_sub adds the estimated subsistence farmers of 2022 (equal to lo_farm in
    # 2002 and 2012, so estimated for 2022 only).
    d["lo_farm"] = np.log(d.services / d.farm)
    d["lo_sub"] = np.log(d.services / d.farm_sub)
    return d


def record(table, wave, outcome, est, n, G, sectors, terms, extra=None):
    for t in terms:
        r = est.loc[t]
        ROWS.append({"table": table, "wave": wave, "outcome": outcome, "term": t, "coef": r.coef, "se": r.se,
                     "p_wcb": r.p_wcb, "obs": n, "sectors": sectors, "clusters": G, **(extra or {})})


def section_reg():
    persons = pd.read_parquet(EXTRACT)
    cat = catchment_frame()
    bterms = [f"B{lo}_{hi}" for lo, hi in BANDS]
    for y in WAVES:
        # D1: sector level, quantity
        c = cat[cat.wave == y].copy()
        cells = {t: int(c[t].sum()) for t in bterms}
        for out in ("ln_serv", "serv_share"):
            est, n, G = fe_ols(c, out, bterms + ["log_area", "log_adults"], ["cat"], "district_id", test=bterms)
            record("D1", y, out, est, n, G, c.sid.nunique(), bterms + ["log_area", "log_adults"],
                   {f"n_{t}": cells[t] for t in bterms})
            log(f"D1 {y} {out}: " + ", ".join(f"{t} {est.loc[t, 'coef']:+.3f} [{est.loc[t, 'p_wcb']:.3f}]" for t in bterms))
        # D1-LO: log odds of services to farm workers, same right-hand side
        for out, farm in (("lo_farm", "farm"), ("lo_sub", "farm_sub")):
            if out == "lo_sub" and y != 2022:
                continue
            est, n, G = fe_ols(c, out, bterms + ["log_area", "log_adults"], ["cat"], "district_id", test=bterms)
            record("D1", y, out, est, n, G, c.sid.nunique(), bterms + ["log_area", "log_adults"],
                   {**{f"n_{t}": cells[t] for t in bterms}, "mean_ratio": (c.services / c[farm]).mean()})
            log(f"D1-LO {y} {out}: " + ", ".join(f"{t} {est.loc[t, 'coef']:+.3f} [{est.loc[t, 'p_wcb']:.3f}]" for t in bterms))
        # D2: person level, housing on services x band
        p = persons[persons.wave == y].merge(c[["sid", "cat"] + bterms], on="sid", how="inner", validate="m:1")
        p = p.dropna(subset=["H"])
        inter = []
        for t in bterms:
            p[f"S_x_{t}"] = p.S * p[t]
            inter.append(f"S_x_{t}")
        xs = ["S"] + bterms + inter + X_COLS
        xs = [x for x in xs if p[x].std() > 0]
        est, n, G = fe_ols(p, "H", xs, ["cat"], "district_id", test=["S"] + inter)
        record("D2", y, "H", est, n, G, p.sid.nunique(), xs,
               {"mean_H": p.H.mean(), "mean_H_farm": p.loc[p.S == 0, "H"].mean(), "share_S": p.S.mean()})
        log(f"D2 {y}: N {n:,}; S {est.loc['S', 'coef']:+.2f}; " +
            ", ".join(f"{t} {est.loc[t, 'coef']:+.2f} [{est.loc[t, 'p_wcb']:.3f}]" for t in inter))
        # S: person level, housing on services x sector services share (all 381 sectors)
        q = persons[persons.wave == y].dropna(subset=["H", "Sh"]).copy()
        q["Sh10"] = (q.Sh - q.drop_duplicates("sid").Sh.mean()) / 10
        q["S_x_Sh10"] = q.S * q.Sh10
        xs = ["S", "Sh10", "S_x_Sh10"] + [x for x in X_COLS if q[x].std() > 0]
        est, n, G = fe_ols(q, "H", xs, ["district_id"], "district_id", test=["S", "Sh10", "S_x_Sh10"])
        sec = q.drop_duplicates("sid").Sh
        record("S", y, "H", est, n, G, q.sid.nunique(), xs,
               {"mean_H": q.H.mean(), "mean_H_farm": q.loc[q.S == 0, "H"].mean(), "share_S": q.S.mean(),
                "Sh_mean": sec.mean(), "Sh_sd": sec.std(), "Sh_p10": sec.quantile(.1), "Sh_p90": sec.quantile(.9)})
        log(f"S {y}: N {n:,}; S {est.loc['S', 'coef']:+.2f}, Sh10 {est.loc['Sh10', 'coef']:+.2f}, "
            f"S x Sh10 {est.loc['S_x_Sh10', 'coef']:+.2f} [{est.loc['S_x_Sh10', 'p_wcb']:.3f}]")
        # S with sector fixed effects: Sh_s is absorbed (no kappa); theta from within-sector services vs farm only
        xs = ["S", "S_x_Sh10"] + [x for x in X_COLS if q[x].std() > 0]
        est, n, G = fe_ols(q, "H", xs, ["sid"], "district_id", test=["S", "S_x_Sh10"])
        record("SFE", y, "H", est, n, G, q.sid.nunique(), xs,
               {"mean_H": q.H.mean(), "mean_H_farm": q.loc[q.S == 0, "H"].mean(), "share_S": q.S.mean(),
                "Sh_mean": sec.mean(), "Sh_sd": sec.std(), "Sh_p10": sec.quantile(.1), "Sh_p90": sec.quantile(.9)})
        log(f"SFE {y}: N {n:,}; S {est.loc['S', 'coef']:+.2f}, "
            f"S x Sh10 {est.loc['S_x_Sh10', 'coef']:+.2f} [{est.loc['S_x_Sh10', 'p_wcb']:.3f}]")
    section_reg_migrants(persons, cat, bterms)
    P.TABLES_REG.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


D1M_OUT = ["serv_p100", "serv_NATIVE_p100", "serv_LIFETIME_p100", "serv_RECENT_p100", "recent_p100", "nat_share"]


def _d2(p, bterms, extra=()):
    """D2 design on a person sample p (already merged with bands): returns est, n, G, xs, p."""
    p = p.dropna(subset=["H"]).copy()
    inter = []
    for t in bterms:
        p[f"S_x_{t}"] = p.S * p[t]
        inter.append(f"S_x_{t}")
    xs = [x for x in ["S"] + bterms + inter + list(extra) + X_COLS if p[x].std() > 0]
    est, n, G = fe_ols(p, "H", xs, ["cat"], "district_id", test=[t for t in ["S"] + inter if t in xs])
    return est, n, G, xs, p


def section_reg_migrants(persons, cat, bterms):
    """D1-M and D2-M (2012, 2022) and robustness R (D2 and S with ln adults_s, all waves)."""
    mig = pd.read_parquet(SECTOR_MIG)
    for y in MIG_WAVES:
        c = cat[cat.wave == y].merge(mig, on=["sid", "wave"], how="left", validate="1:1")
        for out in D1M_OUT:
            est, n, G = fe_ols(c, out, bterms + ["log_area", "log_adults"], ["cat"], "district_id", test=bterms)
            record("D1M", y, out, est, n, G, c.sid.nunique(), bterms + ["log_area", "log_adults"],
                   {"mean_y": c[out].mean()})
            log(f"D1M {y} {out}: " + ", ".join(f"{t} {est.loc[t, 'coef']:+.2f} [{est.loc[t, 'p_wcb']:.3f}]" for t in bterms[:2]))
        base = persons[persons.wave == y].merge(c[["sid", "cat"] + bterms], on="sid", how="inner", validate="m:1")
        for k in MIG_GROUPS:
            est, n, G, xs, p = _d2(base[base.mig == k], bterms)
            cells = {"n_serv_0_5": int(((p.S == 1) & (p.B0_5 == 1)).sum()), "n_farm_0_5": int(((p.S == 0) & (p.B0_5 == 1)).sum())}
            record(f"D2M_{k}", y, "H", est, n, G, p.sid.nunique(), xs,
                   {"mean_H_farm": p.loc[p.S == 0, "H"].mean(), "share_S": p.S.mean(), **cells})
            log(f"D2M {y} {k}: N {n:,}; S {est.loc['S', 'coef']:+.2f}; S_x_B0_5 {est.loc['S_x_B0_5', 'coef']:+.2f} "
                f"[{est.loc['S_x_B0_5', 'p_wcb']:.3f}]")
    for y in WAVES:
        c = cat[cat.wave == y]
        p = persons[persons.wave == y].merge(c[["sid", "cat", "log_adults"] + bterms], on="sid", how="inner",
                                             validate="m:1")
        est, n, G, xs, p = _d2(p, bterms, extra=["log_adults"])
        record("RD2", y, "H", est, n, G, p.sid.nunique(), xs, {"mean_H_farm": p.loc[p.S == 0, "H"].mean(),
                                                               "share_S": p.S.mean()})
        q = persons[persons.wave == y].dropna(subset=["H", "Sh"]).merge(c[["sid", "log_adults"]], on="sid",
                                                                        validate="m:1")
        q["Sh10"] = (q.Sh - q.drop_duplicates("sid").Sh.mean()) / 10
        q["S_x_Sh10"] = q.S * q.Sh10
        xs = ["S", "Sh10", "S_x_Sh10", "log_adults"] + [x for x in X_COLS if q[x].std() > 0]
        est, n, G = fe_ols(q, "H", xs, ["district_id"], "district_id", test=["S", "Sh10", "S_x_Sh10", "log_adults"])
        record("RS", y, "H", est, n, G, q.sid.nunique(), xs, {"mean_H_farm": q.loc[q.S == 0, "H"].mean(),
                                                              "share_S": q.S.mean()})
        log(f"R {y}: S x Sh10 {est.loc['S_x_Sh10', 'coef']:+.2f} [{est.loc['S_x_Sh10', 'p_wcb']:.3f}], "
            f"ln adults {est.loc['log_adults', 'coef']:+.2f}")


# ---------------------------------------------------------------- tables
def _block(res, table, outcomes, terms, labels, d=3):
    """rows: one coefficient block per term; columns: outcome x wave."""
    lines = []
    for t, lab in zip(terms, labels):
        cs = [aer_tex.cells(res[(res.table == table) & (res.outcome == o) & (res.wave == y) & (res.term == t)].iloc[0], d)
              for o in outcomes for y in WAVES]
        for i in range(3):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    return lines


def _foot(res, table, outcomes, items):
    lines = []
    for name, f in items:
        vals = [f(res[(res.table == table) & (res.outcome == o) & (res.wave == y)].iloc[0]) for o in outcomes for y in WAVES]
        lines.append(f"{name} & " + " & ".join(vals) + r" \\")
    return lines


COMMON = (r"Census 2002, 2012, 2022; each wave a separate cross-section. Standard errors clustered by district in "
          r"parentheses; wild cluster restricted bootstrap p-values (Webb weights, 9,999 draws) in brackets, shown for "
          r"the focal terms only; stars use the bootstrap p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")


D1LO_COLS = [("D1", 2002, "lo_farm"), ("D1", 2012, "lo_farm"), ("D1", 2022, "lo_farm"), ("D1", 2022, "lo_sub")]
D1LO_CAPTION = "Log Odds of Services to Farm Workers and Distance to the Park, Sector Level (D1-LO)"
D1LO_EQ = (r"$\ln(N^{serv}_s/N^{farm}_s)=\alpha_{p(s)}+\sum_{b}\delta_b\,\mathbf{1}[\text{km}_s\in b]+\lambda_1\ln\text{area}_s"
           r"+\lambda_2\ln\text{adults}_s+\varepsilon_s$")
D1LO_HEAD = [r" & \multicolumn{3}{c}{Census farm count} & \shortstack{Incl.\\subsistence} \\", r"\cmidrule(lr){2-4}",
             r" & 2002 & 2012 & 2022 & 2022 \\", r" & (1) & (2) & (3) & (4) \\"]
D1LO_FOOT = [("Mean $N^{serv}_s/N^{farm}_s$", lambda r: f"{r.mean_ratio:.3f}")]
D1LO_NOTE = (r"Unit: sector; all 381 sectors outside Kigali City; catchment and distance as in Table D1 (parks open at "
             r"the Census). Outcome: log of Census-weighted services workers (ISIC G--U) over farm workers (ISIC A), "
             r"both aged 16+, the model's $\ln((1-\lambda)/\lambda)$. A coefficient of $b$ means the ratio of services "
             r"to farm workers is $100(e^{b}-1)$ percent higher than beyond 30 km. The 2022 Census counts farming as "
             r"work only if mainly for the market (column 3); column 4 adds the estimated subsistence farmers of 2022 "
             r"(adults 20--64) to the farm count. ")


def _d1lo_body(res, bterms, blabs):
    """Table D1-LO body: all six bands, controls, footer. Columns D1LO_COLS."""
    body = _blk(res, D1LO_COLS, bterms, blabs, d=3)
    body += _blk(res, D1LO_COLS, ["log_area", "log_adults"], [r"$\ln$ area", r"$\ln$ adults 16+"], d=3, pval=False)
    return body + [r"\midrule"] + _ft(res, D1LO_COLS, D1LO_FOOT + [
        ("Sectors (observations)", lambda r: f"{int(r.obs):,}"), ("Districts (clusters)", lambda r: f"{int(r.clusters)}"),
        ("Catchment FE", lambda r: "Yes")])


def section_tex():
    res = pd.read_csv(RESULTS)
    bterms = [f"B{lo}_{hi}" for lo, hi in BANDS]
    blabs = [f"{lo}--{hi} km" for lo, hi in BANDS]
    waves = " & ".join(str(y) for y in WAVES)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.7in]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb}", r"\begin{document}"]

    # D1
    head = [r" & \multicolumn{3}{c}{$\ln N^{serv}_s$} & \multicolumn{3}{c}{Services share of farm + services (pp)} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}", f" & {waves} & {waves} \\\\",
            " & " + " & ".join(f"({i})" for i in range(1, 7)) + r" \\"]
    body = _block(res, "D1", ["ln_serv", "serv_share"], bterms + ["log_area", "log_adults"],
                  blabs + [r"$\ln$ area", r"$\ln$ adults 16+"])
    body += [r"\midrule"] + _foot(res, "D1", ["ln_serv", "serv_share"], [
        ("Sectors (observations)", lambda r: f"{int(r.obs):,}"), ("Districts (clusters)", lambda r: f"{int(r.clusters)}"),
        ("Catchment FE", lambda r: "Yes")])
    cellnote = "; ".join(f"{lab}: " + "/".join(str(int(res[(res.table == 'D1') & (res.wave == y)].iloc[0][f'n_{t}']))
                                                for y in WAVES) for t, lab in zip(bterms, blabs))
    out += aer_tex.threeparttable("Services Work and Distance to the Park, Sector Level (D1)",
                 r"$Y_s=\alpha_{p(s)}+\sum_{b}\delta_b\,\mathbf{1}[\text{km}_s\in b]+\lambda_1\ln\text{area}_s+\lambda_2\ln\text{adults}_s+\varepsilon_s$",
                 6, head, body,
                 COMMON + r"Unit: sector; all 381 sectors outside Kigali City. "
                 r"$p(s)$: catchment, the nearest park open at the Census: Volcanoes, Akagera or Nyungwe in 2002 and "
                 r"2012; these plus Gishwati-Mukura (opened 2015) in 2022, when 95 sectors move to its catchment. "
                 r"Distance from the sector centroid to its park's boundary; 30 km and over omitted. $N^{serv}_s$: Census-weighted "
                 r"workers aged 16+ whose main work is in ISIC G--U. Sectors per band (2002/2012/2022): " + cellnote + ".")
    out.append(r"\clearpage")

    # D1-LO
    out += aer_tex.threeparttable(D1LO_CAPTION, D1LO_EQ, 4, D1LO_HEAD, _d1lo_body(res, bterms, blabs),
                                  COMMON + D1LO_NOTE)
    out.append(r"\clearpage")

    # D2
    head = [r" & \multicolumn{3}{c}{Housing index $H_i$ (0--100)} \\", r"\cmidrule(lr){2-4}", f" & {waves} \\\\",
            " & (1) & (2) & (3) \\\\"]
    body = _block(res, "D2", ["H"], ["S"] + [f"S_x_{t}" for t in bterms] + bterms,
                  [r"Services worker $S_i$"] + [rf"$S_i\times$ {b}" for b in blabs] + blabs, d=2)
    body += [r"\midrule"] + _foot(res, "D2", ["H"], [
        ("Mean $H$, farm workers", lambda r: f"{r.mean_H_farm:.1f}"), ("Share services", lambda r: f"{r.share_S:.3f}"),
        ("Workers (observations)", lambda r: f"{int(r.obs):,}"), ("Sectors", lambda r: f"{int(r.sectors)}"),
        ("Districts (clusters)", lambda r: f"{int(r.clusters)}"), ("Catchment FE, $X_i$", lambda r: "Yes")])
    out += aer_tex.threeparttable("Services--Farm Housing Gap by Distance to the Park, Person Level (D2)",
                 r"$H_i=\alpha_{p(s)}+\beta S_i+\sum_b\delta_b B_{bs}+\sum_b\theta_b\,S_iB_{bs}+X_i'\gamma+\varepsilon_i$",
                 3, head, body,
                 COMMON + r"Unit: Census sample record; residents aged 16--64 in the 381 sectors of the D1 table whose "
                 r"main work is farm (ISIC A) or services (G--U), with a housing index. $H_i$: 100 $\times$ mean of "
                 r"four household indicators (brick, block or stone wall; improved floor; improved water; private "
                 r"toilet). $\theta_b$: services--farm gap in band $b$ minus the gap beyond 30 km. $X_i$: female, "
                 r"urban, age bands (25--29 omitted), education (primary omitted). Unweighted. In 2022 farm work "
                 r"counts only if mainly for the market.")
    out.append(r"\clearpage")

    # S
    head = [r" & \multicolumn{3}{c}{Housing index $H_i$ (0--100)} \\", r"\cmidrule(lr){2-4}", f" & {waves} \\\\",
            " & (1) & (2) & (3) \\\\"]
    body = _block(res, "S", ["H"], ["S", "S_x_Sh10", "Sh10"],
                  [r"Services worker $S_i$", r"$S_i\times Sh_s$ (per 10 pp)", r"$Sh_s$ (per 10 pp)"], d=2)
    body += [r"\midrule"] + _foot(res, "S", ["H"], [
        ("Mean $H$, farm workers", lambda r: f"{r.mean_H_farm:.1f}"), ("Share services", lambda r: f"{r.share_S:.3f}"),
        ("$Sh_s$ mean (sd)", lambda r: f"{r.Sh_mean:.1f} ({r.Sh_sd:.1f})"),
        ("$Sh_s$ p10--p90", lambda r: f"{r.Sh_p10:.1f}--{r.Sh_p90:.1f}"),
        ("Workers (observations)", lambda r: f"{int(r.obs):,}"), ("Sectors", lambda r: f"{int(r.sectors)}"),
        ("Districts (clusters)", lambda r: f"{int(r.clusters)}"), ("District FE, $X_i$", lambda r: "Yes")])
    out += aer_tex.threeparttable("Services--Farm Housing Gap by Sector Services Share, Person Level (S)",
                 r"$H_i=\alpha_{d(s)}+\beta S_i+\kappa\,Sh_s+\theta\,S_i\,Sh_s+X_i'\gamma+\varepsilon_i$",
                 3, head, body,
                 COMMON + r"Unit: Census sample record; residents aged 16--64 in the 381 sectors outside Kigali City "
                 r"whose main work is farm or services, with a housing index. $Sh_s$: services workers as a share of "
                 r"farm plus services workers aged 16+ in the sector, centred at the wave's sector mean, in units of "
                 r"10 percentage points. $\theta$: change in the services--farm housing gap per 10 pp more services "
                 r"work; Lewis predicts $\theta=0$. $H_i$ and $X_i$ as in the D2 table. Unweighted.")
    out.append(r"\clearpage")

    # S with sector fixed effects
    body = _block(res, "SFE", ["H"], ["S", "S_x_Sh10"],
                  [r"Services worker $S_i$", r"$S_i\times Sh_s$ (per 10 pp)"], d=2)
    body += [r"\midrule"] + _foot(res, "SFE", ["H"], [
        ("Mean $H$, farm workers", lambda r: f"{r.mean_H_farm:.1f}"), ("Share services", lambda r: f"{r.share_S:.3f}"),
        ("$Sh_s$ mean (sd)", lambda r: f"{r.Sh_mean:.1f} ({r.Sh_sd:.1f})"),
        ("Workers (observations)", lambda r: f"{int(r.obs):,}"), ("Sectors (fixed effects)", lambda r: f"{int(r.sectors)}"),
        ("Districts (clusters)", lambda r: f"{int(r.clusters)}"), ("Sector FE, $X_i$", lambda r: "Yes")])
    out += aer_tex.threeparttable("Services--Farm Housing Gap by Sector Services Share, Sector Fixed Effects (S-FE)",
                 r"$H_i=\alpha_{s}+\beta S_i+\theta\,S_i\,Sh_s+X_i'\gamma+\varepsilon_i$",
                 3, head, body,
                 COMMON + r"As the S table, with sector fixed effects in place of district fixed effects. $Sh_s$ "
                 r"varies only by sector and is absorbed, so $\kappa$ is not identified. $\beta$: services--farm "
                 r"housing gap among workers in the same sector with the same $X_i$, at the wave's mean services "
                 r"share. $\theta$: change in that within-sector gap per 10 pp more services work; Lewis predicts "
                 r"$\theta=0$. Unweighted.")
    out.append(r"\clearpage")

    # Appendix: coefficients on the worker controls X_i, both person-level tables
    xlabs = {"female": "Female", "urban": "Urban"}
    xlabs.update({f"age_{a}": f"Age {a}" for a in AGE_LABELS})
    xlabs.update({f"edu_{e}": f"Education: {e.replace('_', ' ')}" for e in ("none", "secondary", "tertiary", "not_stated")})
    head = [r" & \multicolumn{3}{c}{Table D2} & \multicolumn{3}{c}{Table S} & \multicolumn{3}{c}{Table S-FE} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}",
            f" & {waves} & {waves} & {waves} \\\\", " & " + " & ".join(f"({i})" for i in range(1, 10)) + r" \\"]
    body = []
    for x in X_COLS:
        cs = []
        for t in ("D2", "S", "SFE"):
            for y in WAVES:
                r = res[(res.table == t) & (res.wave == y) & (res.term == x)]
                cs.append(aer_tex.cells(r.iloc[0], 2)[:2] if len(r) else ("", ""))
        body.append(f"{xlabs[x]} & " + " & ".join(c[0] for c in cs) + r" \\")
        body.append(" & " + " & ".join(c[1] for c in cs) + r" \\")
    out += aer_tex.threeparttable("Coefficients on the Worker Controls $X_i$ (Tables D2, S and S-FE)",
                 r"Same regressions as Tables D2, S and S-FE; coefficients on $X_i$", 9, head, body,
                 r"Omitted categories: male, rural, age 25--29, primary education. Standard errors clustered by "
                 r"district in parentheses; no bootstrap p-values for controls. Blank: no variation in that sample.")
    out += tex_migrants(res, bterms, blabs)
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n")
    log(f"-> {TEX}")


def _g(res, table, wave, outcome, term=None):
    q = res[(res.table == table) & (res.wave == wave) & (res.outcome == outcome)]
    if term is not None:
        q = q[q.term == term]
    return q.iloc[0] if len(q) else None


def _blk(res, cols, terms, labels, d=2, pval=True):
    """cols: list of (table, wave, outcome); blank cells where a term is absent."""
    lines = []
    for t, lab in zip(terms, labels):
        cs = [aer_tex.cells(r, d) if (r := _g(res, *c, t)) is not None else ("", "", "") for c in cols]
        for i in range(3 if pval else 2):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(x[i] for x in cs) + r" \\")
    return lines


def _ft(res, cols, items):
    return [f"{name} & " + " & ".join(fn(_g(res, *c)) for c in cols) + r" \\" for name, fn in items]


MIGNOTE = (r"Migrant status (2012 and 2022; adults 16+): recent = moved in from another district or from abroad within "
           r"the last five years (moves within a district are missed); lifetime = not recent, born in another district "
           r"or abroad; native = not recent, born in the current district. ")


def tex_migrants(res, bterms, blabs):
    out = []
    xl = {"female": "Female", "urban": "Urban", **{f"age_{a}": f"Age {a}" for a in AGE_LABELS},
          **{f"edu_{e}": f"Education: {e.replace('_', ' ')}" for e in ("none", "secondary", "tertiary", "not_stated")}}
    # D1-M, one table per wave
    labs = [r"All", "Natives", "Lifetime", "Recent", r"\shortstack{Recent in-migrants\\(any activity)}",
            r"\shortstack{Native services\\share (pp)}"]
    for y in MIG_WAVES:
        cols = [("D1M", y, o) for o in D1M_OUT]
        head = [r" & \multicolumn{4}{c}{Services workers per 100 adults} & & \\", r"\cmidrule(lr){2-5}",
                " & " + " & ".join(labs) + r" \\", " & " + " & ".join(f"({i})" for i in range(1, 7)) + r" \\"]
        body = _blk(res, cols, bterms, blabs) + _blk(res, cols, ["log_area", "log_adults"],
                                                     [r"$\ln$ area", r"$\ln$ adults 16+"], pval=False)
        body += [r"\midrule"] + _ft(res, cols, [("Mean $Y$", lambda r: f"{r.mean_y:.2f}"),
                                                ("Sectors (observations)", lambda r: f"{int(r.obs)}"),
                                                ("Districts (clusters)", lambda r: f"{int(r.clusters)}"),
                                                ("Catchment FE", lambda r: "Yes")])
        out += aer_tex.threeparttable(f"Who Fills Near-Park Services Work: Natives and Migrants, Sector Level, {y} (D1-M)",
                     r"$Y_s=\alpha_{p(s)}+\sum_{b}\delta_b\,\mathbf{1}[\text{km}_s\in b]+\lambda_1\ln\text{area}_s+\lambda_2\ln\text{adults}_s+\varepsilon_s$",
                     6, head, body,
                     COMMON + r"Unit: sector; all 381 sectors outside Kigali City; catchment and distance as in Table "
                     r"D1 (parks open at the Census). Outcomes are Census-weighted counts per 100 adults aged 16+ in "
                     r"the sector: services workers (ISIC G--U) in total and by migrant status (columns 2--4 sum to "
                     r"column 1 less workers of unknown status), all recent in-migrants (column 5), and the services "
                     r"share of native farm plus services workers (column 6). " + MIGNOTE)
        out.append(r"\clearpage")
    # D2-M
    cols = [(f"D2M_{k}", y, "H") for k in MIG_GROUPS for y in MIG_WAVES]
    head = [r" & \multicolumn{2}{c}{Natives} & \multicolumn{2}{c}{Lifetime migrants} & \multicolumn{2}{c}{Recent migrants} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}", " & " + " & ".join(str(y) for _, y, _ in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 7)) + r" \\"]
    inter = [f"S_x_{t}" for t in bterms]
    body = _blk(res, cols, ["S"] + inter, [r"Services worker $S_i$"] + [rf"$S_i\times$ {b}" for b in blabs])
    body += _blk(res, cols, bterms, blabs, pval=False)
    body += [r"\midrule"] + _ft(res, cols, [
        ("Mean $H$, farm workers", lambda r: f"{r.mean_H_farm:.1f}"), ("Share services", lambda r: f"{r.share_S:.3f}"),
        ("Services / farm workers at 0--5 km", lambda r: f"{int(r.n_serv_0_5):,} / {int(r.n_farm_0_5):,}"),
        ("Workers (observations)", lambda r: f"{int(r.obs):,}"), ("Sectors", lambda r: f"{int(r.sectors)}"),
        ("Districts (clusters)", lambda r: f"{int(r.clusters)}"), ("Catchment FE, $X_i$", lambda r: "Yes")])
    out += aer_tex.threeparttable("Services--Farm Housing Gap by Distance to the Park, by Migrant Status (D2-M)",
                 r"$H_i=\alpha_{p(s)}+\beta S_i+\sum_b\delta_b B_{bs}+\sum_b\theta_b\,S_iB_{bs}+X_i'\gamma+\varepsilon_i$, within each migrant group",
                 6, head, body,
                 COMMON + r"Table D2 run separately for each migrant group. $\theta_b$: services--farm housing gap in "
                 r"band $b$ minus the gap beyond 30 km, within the group. Controls $X_i$ in the appendix table. "
                 + MIGNOTE + "Unweighted.")
    out.append(r"\clearpage")
    body = []
    for x in X_COLS:
        cs = [aer_tex.cells(r, 2)[:2] if (r := _g(res, *c, x)) is not None else ("", "") for c in cols]
        body += [f"{xl[x]} & " + " & ".join(c[0] for c in cs) + r" \\", " & " + " & ".join(c[1] for c in cs) + r" \\"]
    out += aer_tex.threeparttable("Coefficients on the Worker Controls $X_i$ (Table D2-M)", r"Same regressions as Table D2-M", 6, head,
                 body, r"Omitted categories: male, rural, age 25--29, primary education. Standard errors clustered by "
                 r"district in parentheses. Blank: no variation in that sample.")
    out.append(r"\clearpage")
    # Robustness: ln adults added
    waves = " & ".join(str(y) for y in WAVES)
    cols = [("RD2", y, "H") for y in WAVES] + [("RS", y, "H") for y in WAVES]
    head = [r" & \multicolumn{3}{c}{Table D2 + $\ln$ adults$_s$} & \multicolumn{3}{c}{Table S + $\ln$ adults$_s$} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}", f" & {waves} & {waves} \\\\",
            " & " + " & ".join(f"({i})" for i in range(1, 7)) + r" \\"]
    body = _blk(res, cols, ["S"] + inter + ["S_x_Sh10", "Sh10", "log_adults"],
                [r"Services worker $S_i$"] + [rf"$S_i\times$ {b}" for b in blabs] +
                [r"$S_i\times Sh_s$ (per 10 pp)", r"$Sh_s$ (per 10 pp)", r"$\ln$ adults$_s$"])
    body += _blk(res, cols, bterms, blabs, pval=False)
    body += [r"\midrule"] + _ft(res, cols, [
        ("Workers (observations)", lambda r: f"{int(r.obs):,}"), ("Sectors", lambda r: f"{int(r.sectors)}"),
        ("Districts (clusters)", lambda r: f"{int(r.clusters)}"),
        ("Fixed effects", lambda r: "Catchment" if r.table == "RD2" else "District"), ("$X_i$", lambda r: "Yes")])
    out += aer_tex.threeparttable(r"Robustness: Sector Population Added (Tables D2 and S with $\ln$ adults$_s$)",
                 r"Tables D2 and S, each with $\lambda\ln\text{adults}_s$ added", 6, head, body,
                 COMMON + r"$\ln$ adults$_s$: log of Census-weighted adults aged 16+ in the sector. Population near the "
                 r"parks is itself an outcome of demand (in-migration), so this is a robustness check, not the main "
                 r"specification. All other terms as in Tables D2 and S. Unweighted.")
    out.append(r"\clearpage")
    return out


# ---- slide versions of D1 and D1-M ------------------------------------------------------------------------------
N_NEAR = 3      # distance bands printed on the slide tables: 0-5, 5-10 and 10-15 km


def _far_note(res, cols, far):
    """One sentence on the bands that are estimated and not printed, worded from their smallest bootstrap p-value."""
    pmin = min(_g(res, *c, t).p_wcb for c in cols for t in far)
    if pmin < 0.05:
        raise ValueError(f"a band beyond 15 km is significant at 5% (p = {pmin:.3f}): print it, do not collapse it")
    level = "10" if pmin >= 0.10 else "5"
    return (r"Bands 15--20, 20--25 and 25--30 km are in the regression and not shown: none differs from zero at the "
            rf"{level}\% level.")


def _slide_table(res, stem, cols, d, head, foot, notes, bterms, blabs):
    """Full-table regression with the far bands replaced by one indicator row; written as a standalone PDF."""
    near, far = bterms[:N_NEAR], bterms[N_NEAR:]
    body = _blk(res, cols, near, blabs[:N_NEAR], d=d)
    body += _blk(res, cols, ["log_area", "log_adults"], [r"$\ln$ area", r"$\ln$ adults 16+"], d=d, pval=False)
    body += [r"\midrule", "15--30 km bands (three) & " + " & ".join("Yes" for _ in cols) + r" \\"]
    body += _ft(res, cols, foot + [("Sectors within 0--5 km", lambda r: f"{int(_g(res, 'D1', r.wave, 'ln_serv').n_B0_5)}"),
                                   ("Sectors (observations)", lambda r: f"{int(r.obs)}"),
                                   ("Districts (clusters)", lambda r: f"{int(r.clusters)}"),
                                   ("Catchment FE", lambda r: "Yes")])
    eq = (r"$Y_s=\alpha_{p(s)}+\sum_{b}\delta_b\,\mathbf{1}[\text{km}_s\in b]+\lambda_1\ln\text{area}_s"
          r"+\lambda_2\ln\text{adults}_s+\varepsilon_s$")
    f = slide_tables.standalone(stem, aer_tex.threeparttable("", eq, len(cols), head, body, notes + _far_note(res, cols, far)))
    log(f"-> {f.with_suffix('.pdf')}")


def section_slides():
    """D1 and D1-M as slide tables. Same estimates as section_tex (read from RESULTS, nothing re-estimated)."""
    res = pd.read_csv(RESULTS)
    bterms = [f"B{lo}_{hi}" for lo, hi in BANDS]
    blabs = [f"{lo}--{hi} km" for lo, hi in BANDS]
    nums = " & " + " & ".join(f"({i})" for i in range(1, 7)) + r" \\"

    # D1: three waves, two outcomes. No notes beyond the sentence on the bands not shown.
    waves = " & ".join(str(y) for y in WAVES)
    head = [r" & \multicolumn{3}{c}{$\ln N^{serv}_s$} & \multicolumn{3}{c}{Services share of farm + services (pp)} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}", f" & {waves} & {waves} \\\\", nums]
    _slide_table(res, "census_d1_slide", [("D1", y, o) for o in ("ln_serv", "serv_share") for y in WAVES], 3, head,
                 [], "", bterms, blabs)

    # D1-LO: log odds of services to farm workers. Same layout as D1.
    _slide_table(res, "census_d1lo_slide", D1LO_COLS, 3, D1LO_HEAD, D1LO_FOOT, D1LO_NOTE, bterms, blabs)

    # D1-M: one table per wave. Notes keep the outcome and migrant definitions only.
    labs = [r"All", "Natives", "Lifetime", "Recent", r"\shortstack{Recent in-migrants\\(any activity)}",
            r"\shortstack{Native services\\share (pp)}"]
    head = [r" & \multicolumn{4}{c}{Services workers per 100 adults} & & \\", r"\cmidrule(lr){2-5}",
            " & " + " & ".join(labs) + r" \\", nums]
    notes = (r"Outcomes are Census-weighted counts per 100 adults aged 16+ in the sector: services workers (ISIC G--U) "
             r"in total and by migrant status, all recent in-migrants (column 5), and the services share of native "
             r"farm plus services workers (column 6). " + MIGNOTE)
    for y in MIG_WAVES:
        _slide_table(res, f"census_d1m_{y}_slide", [("D1M", y, o) for o in D1M_OUT], 2, head,
                     [("Mean $Y$", lambda r: f"{r.mean_y:.2f}")], notes, bterms, blabs)

    # D1 complete (all six bands, full notes), for the annex
    f = slide_tables.standalone("census_d1_full", slide_tables.full_table(
        TEX, "Services Work and Distance to the Park, Sector Level (D1)"))
    log(f"-> {f.with_suffix('.pdf')}")
    f = slide_tables.standalone("census_d1lo_full", slide_tables.full_table(TEX, D1LO_CAPTION))
    log(f"-> {f.with_suffix('.pdf')}")


SECTIONS = {"build": section_build, "reg": section_reg, "tex": section_tex, "slides": section_slides}


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", nargs="+", choices=list(SECTIONS))
    a.add_argument("--list", action="store_true")
    args = a.parse_args(argv)
    if args.list:
        print("\n".join(SECTIONS))
        return 0
    for k in args.only or SECTIONS:
        SECTIONS[k]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
