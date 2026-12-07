"""
lewis_lfs_subsistence.py -- services workers vs subsistence producers in the Labour Force Survey, at the individual
level, and where migrants work.

Lewis (1954): the modern (services) sector draws labour from a traditional sector whose income is tied to subsistence.
This script compares the two groups person by person, with no spatial design: the LFS is used only as a national
cross-section of individuals (district x year fixed effects are controls, not the source of variation).

Data: harmonised LFS person and household files (3_Final/LFS_pooled_person.dta, LFS_pooled_household.dta).
Sample: residents aged 16-64 outside Kigali City (districts 11-13 dropped).
Repeat interviews: the LFS revisits households within a year (2-4 visits). One interview is kept per person and year:
  the first visit (lowest quarter; in 2022, which has no quarter variable, the first record in file order). The
  household record of that household's first visit supplies the household outcomes.

Groups (mutually exclusive):
  SERV   employed (NISR labour force status = employed), main job in ISIC sections G-U (codes 7-21), any status in
         employment. Services are not split into sub-categories.
  SUBS   subsistence foodstuff producer (NISR derived flag) and not employed: produces food for own use and has no
         market job. Subsistence producers who also hold a market job are classified by that job.
  MFARM  employed, main job in agriculture (ISIC A): market farming.
  OTHER  everyone else: employed in industry or construction (B-F), unemployed, out of the labour force.

Outcomes (household-level; there is no earnings measure for subsistence producers, who by definition are not paid):
  H  housing index, 0-100 = 100 x mean of four 0/1 components, missing if any component is missing:
       wall_brick      brick, block or stone wall (sun-dried, fired or cement-plastered brick; cement block; stone;
                       wooden planks) -- the Census rule
       improved_floor  wood, tiles, cement or brick (not earth or dung) -- the Census rule
       improved_water  piped, public tap, borehole, protected well or spring, bottled -- the Census rule
       toilet_slab     flush toilet or pit latrine with a slab. DIFFERS FROM THE CENSUS, whose component is sole
                       household use; the LFS does not ask about sharing.
     Asked in 2017, 2021, 2022, 2023 only (not 2018-2020, not 2024-2025).
  E  100 x 1[main lighting source is grid or distributor electricity]. 2017-2023 code 1 (electricity); 2024-2025
     codes 1-2 (national grid, other distributor mini grid). Generators and solar are 0. Asked in 2017 and 2021-2025.

Migration (person-level, mutually exclusive):
  RECENT    moved into the current district from another district or from abroad within the last 5 years (NISR
            derived flag lfs_recent_migration; every flagged person reports 0-5 years since the move and a previous
            district different from the current one). Asked 2018, 2019, 2021-2025.
  LIFETIME  not recent, born in another district or abroad.
  NATIVE    not recent, born in the current district (omitted category).

Regressions (OLS, unweighted; district x year fixed effects; standard errors clustered by PSU (year x PSU); wild
cluster restricted bootstrap p-values, Webb weights, 999 draws, focal terms only):
  T1  Y_i = a_dt + b SERV_i + X_i'g + e_i                     Y in {H, E}; sample SERV + SUBS
  T3  100 x 1[G_i = k] = a_dt + r_R RECENT_i + r_L LIFETIME_i + X_i'g + e_i, k in {SERV, MFARM, SUBS, OTHER}; all adults
  T4  Y_i = a_dt + b SERV_i + r_R RECENT_i + r_L LIFETIME_i + p_R SERV_i RECENT_i + p_L SERV_i LIFETIME_i + X_i'g + e_i
  X_i: female; urban; age bands 16-19, 20-24, 30-34, ..., 60-64 (25-29 omitted); education none (incl. pre-primary),
  lower secondary, upper secondary, tertiary, not stated (primary omitted).
  T2  descriptive: weighted shares of each migrant group in SERV, MFARM, SUBS, OTHER (LFS weights).
Samples: main = 2022-2025; all = every year in which the outcome and the groups exist (H: 2017, 2021-2023;
E: 2017, 2021-2025; migration: 2018, 2021-2025; 2019 has no subsistence flag, 2020 no outcomes or birth district).

Park proximity (district only -- the LFS has no finer location):
  Exp_d = 10 x share of the district's 2012 Census population living in sectors adjacent to a park (units of 10 pp);
  any = the four parks (Volcanoes, Akagera, Nyungwe, Gishwati-Mukura, all open in every LFS year); tour = the three
  tourism parks (Gishwati-Mukura has almost no visitors). 14 of 27 districts outside Kigali have any exposure.
  From district-park-exposure-border.csv (2012 shares: before the sample, so not moved by later migration).
  T5  Y_i = a_dt + b S_i + f S_i Exp_d + X_i'g + e_i               (Exp_d alone is absorbed by a_dt)
  T6  100 x 1[G_i = k] = a_dt + r_R R_i + r_L L_i + y_R R_i Exp_d + y_L L_i Exp_d + X_i'g + e_i
  The interaction varies across 27 districts only: standard errors clustered by DISTRICT, wild cluster restricted
  bootstrap p-values with 9,999 draws.

Sections (python micro-analysis/lewis_lfs_subsistence.py --list)
  build   person extract -> data/harmonized/extracts/lfs_lewis_persons.parquet
  reg     T1, T3, T4 and T2 shares -> output/tables/regressions/lewis_lfs_subsistence.csv
  tex     docs/lewis_lfs_subsistence_tables.tex (AER layout; compile with pdflatex)
  prox    T5, T6 -> output/tables/regressions/lewis_lfs_proximity.csv, docs/lewis_lfs_proximity_tables.tex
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

LFS = P.NISR / "Labour-Force-Survey-LFS/3_Final"
EXTRACT = P.HARM_EXTRACTS / "lfs_lewis_persons.parquet"
RESULTS = P.TABLES_REG / "lewis_lfs_subsistence.csv"
TEX = ROOT / "docs" / "lewis_lfs_subsistence_tables.tex"

KIGALI = {11, 12, 13}
MAIN = (2022, 2023, 2024, 2025)
B_DRAWS = 999                     # thousands of PSU clusters: bootstrap and conventional p-values agree; 999 draws
GROUPS = ["SERV", "MFARM", "SUBS", "OTHER"]
GROUP_LAB = {"SERV": "Services", "MFARM": "Market farming", "SUBS": "Subsistence only", "OTHER": "Other"}
AGE_EDGES = [16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65]
AGE_LABELS = ["16-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]
EDU = ("none", "lower_sec", "upper_sec", "tertiary", "not_stated")
X_COLS = ["female", "urban"] + [f"age_{a}" for a in AGE_LABELS if a != "25-29"] + [f"edu_{e}" for e in EDU]
PERSON_COLS = ["lfs_year", "lfs_quarter", "lfs_psu", "lfs_household_id", "lfs_person_id", "lfs_district", "lfs_urban",
               "lfs_weight", "lfs_sex", "lfs_age", "lfs_education_level_highest", "lfs_labour_force_status",
               "lfs_isic_section_main_job", "lfs_subsistence_producer", "lfs_recent_migration",
               "lfs_district_of_birth_2017_2025", "lfs_district_of_birth_2024", "lfs_country_of_birth_2017_2024",
               "lfs_country_of_birth_2025"]
HH_COLS = ["lfs_year", "lfs_quarter", "lfs_household_id", "lfs_wall_material", "lfs_floor_material", "lfs_toilet_type",
           "lfs_drinking_water_2017_2023", "lfs_drinking_water_2021", "lfs_lighting_energy",
           "lfs_lighting_energy_2024_2025"]
ROWS = []


def log(msg):
    print(f"[lewis-lfs] {msg}", flush=True)


def _first_visit(d, keys):
    """One record per key: lowest quarter (2022 has none: file order)."""
    d = d.assign(_q=d.lfs_quarter.fillna(0), _o=np.arange(len(d)))
    return d.sort_values(["_q", "_o"]).drop_duplicates(keys, keep="first").drop(columns=["_q", "_o"])


def household() -> pd.DataFrame:
    h, _ = pyreadstat.read_dta(str(LFS / "LFS_pooled_household.dta"), usecols=HH_COLS)
    h = _first_visit(h, ["lfs_year", "lfs_household_id"])
    out = h[["lfs_year", "lfs_household_id"]].copy()

    def comp(x, yes):
        return x.isin(yes).astype(float).where(x.notna())

    out["wall_brick"] = comp(h.lfs_wall_material, [1, 2, 3, 4, 5, 6])
    out["improved_floor"] = comp(h.lfs_floor_material, [3, 4, 5, 6])
    out["toilet_slab"] = comp(h.lfs_toilet_type, [1, 2, 4])
    w21 = h.lfs_year == 2021                                  # 2021 has its own water codes (bottled = 12)
    out["improved_water"] = np.where(w21, comp(h.lfs_drinking_water_2021, [1, 2, 3, 4, 5, 7, 12]),
                                     comp(h.lfs_drinking_water_2017_2023, [1, 2, 3, 4, 5, 7, 11]))
    comps = ["wall_brick", "improved_floor", "improved_water", "toilet_slab"]
    out["H"] = 100 * out[comps].mean(axis=1, skipna=False)
    late = h.lfs_year >= 2024
    out["E"] = 100 * np.where(late, comp(h.lfs_lighting_energy_2024_2025, [1, 2]), comp(h.lfs_lighting_energy, [1]))
    for y, g in out.groupby("lfs_year"):
        log(f"households {y}: {len(g):,}; H non-missing {g.H.notna().mean():.0%} mean {g.H.mean():.1f}; "
            f"E non-missing {g.E.notna().mean():.0%} mean {g.E.mean():.1f}")
    return out


def section_build():
    d, _ = pyreadstat.read_dta(str(LFS / "LFS_pooled_person.dta"), usecols=PERSON_COLS)
    d = d[d.lfs_age.between(16, 64) & ~d.lfs_district.isin(KIGALI)]
    n0 = len(d)
    d = _first_visit(d, ["lfs_year", "lfs_household_id", "lfs_person_id"])
    log(f"persons 16-64 outside Kigali: {n0:,} interviews -> {len(d):,} persons (first visit per year)")
    p = pd.DataFrame({"year": d.lfs_year.astype(int), "district_id": d.lfs_district.astype(int),
                      "hh": d.lfs_household_id, "weight": d.lfs_weight})
    p["cl"] = p.year.astype(str) + "_" + d.lfs_psu.astype(int).astype(str)
    emp = d.lfs_labour_force_status.eq(1)
    sec = d.lfs_isic_section_main_job
    subs_flag = d.lfs_subsistence_producer.eq(1)
    g = np.select([emp & sec.between(7, 21), emp & sec.eq(1), subs_flag & ~emp], ["SERV", "MFARM", "SUBS"], "OTHER")
    p["group"] = g
    p.loc[d.lfs_subsistence_producer.isna().groupby(d.lfs_year).transform("all").values, "group"] = np.nan  # 2019
    for k in GROUPS:
        p[k] = (p.group == k).astype(float).where(p.group.notna())
    p["subs_also"] = (subs_flag & emp).astype(float)          # subsistence producers with a market job
    # migration
    recent = d.lfs_recent_migration.isin([1, 2])
    has_recent = d.lfs_recent_migration.notna().groupby(d.lfs_year).transform("any")
    dob = d.lfs_district_of_birth_2017_2025.fillna(d.lfs_district_of_birth_2024)
    cob = d.lfs_country_of_birth_2017_2024.fillna(d.lfs_country_of_birth_2025)
    abroad = cob.notna() & cob.ne(1)
    born_else = abroad | (dob.notna() & dob.ne(d.lfs_district))
    known_birth = abroad | dob.notna()
    mig = np.select([recent, born_else, known_birth], ["RECENT", "LIFETIME", "NATIVE"], "")
    p["mig"] = pd.Series(mig, index=d.index).where(has_recent.values & (mig != ""))
    for k in ("RECENT", "LIFETIME"):
        p[k] = (p.mig == k).astype(float).where(p.mig.notna())
    # controls
    p["female"] = d.lfs_sex.eq(2).astype(float)
    p["urban"] = d.lfs_urban.eq(1).astype(float)
    ab = pd.cut(d.lfs_age, AGE_EDGES, right=False, labels=AGE_LABELS)
    for a in AGE_LABELS:
        if a != "25-29":
            p[f"age_{a}"] = (ab == a).astype(float)
    e = d.lfs_education_level_highest
    p["edu_none"] = e.isin([1, 2]).astype(float)
    p["edu_lower_sec"], p["edu_upper_sec"], p["edu_tertiary"] = (e.eq(4).astype(float), e.eq(5).astype(float),
                                                               e.eq(6).astype(float))
    p["edu_not_stated"] = e.isna().astype(float)
    p = p.merge(household(), left_on=["year", "hh"], right_on=["lfs_year", "lfs_household_id"], how="left",
                validate="m:1").drop(columns=["lfs_year", "lfs_household_id"])
    for y, q in p.groupby("year"):
        sh = q.group.value_counts(normalize=True).reindex(GROUPS).fillna(0)
        log(f"{y}: N {len(q):,}; groups " + ", ".join(f"{k} {v:.2f}" for k, v in sh.items()) +
            f"; migration known {q.mig.notna().mean():.0%}; H {q.H.notna().mean():.0%}; E {q.E.notna().mean():.0%}")
    P.check_writable(EXTRACT)
    p.to_parquet(EXTRACT, index=False)
    log(f"-> {EXTRACT}")


# ---------------------------------------------------------------- regressions
def record(table, sample, outcome, est, n, G, terms, extra=None):
    for t in terms:
        r = est.loc[t]
        ROWS.append({"table": table, "sample": sample, "outcome": outcome, "term": t, "coef": r.coef, "se": r.se,
                     "p_wcb": r.p_wcb, "obs": n, "clusters": G, **(extra or {})})


def _xs(d, cols):
    return [c for c in cols if d[c].std() > 0]


def _run(d, y, xs, test):
    d = d.dropna(subset=[y] + xs).copy()
    d["dyr"] = d.district_id.astype(str) + "_" + d.year.astype(str)
    xs = _xs(d, xs)
    est, n, G = fe_ols(d, y, xs, ["dyr"], "cl", B=B_DRAWS, test=[t for t in test if t in xs])
    yrs = "/".join(str(v) for v in sorted(d.year.unique()))
    return est, n, G, xs, d, yrs


def section_reg():
    p = pd.read_parquet(EXTRACT)
    samples = {"main": p[p.year.isin(MAIN)], "all": p}
    # T1: services vs subsistence, housing and electricity
    for s, q in samples.items():
        q = q[q.group.isin(["SERV", "SUBS"])].copy()
        q["SERV"] = (q.group == "SERV").astype(float)
        for y in ("H", "E", "wall_brick", "improved_floor", "improved_water", "toilet_slab"):
            if y != "E" and y != "H" and s != "main":
                continue
            yy = q[y] * (100 if y not in ("H", "E") else 1)
            est, n, G, xs, d, yrs = _run(q.assign(Y=yy), "Y", ["SERV"] + X_COLS, ["SERV"])
            record("T1", s, y, est, n, G, xs, {"years": yrs, "mean_subs": d.loc[d.SERV == 0, "Y"].mean(),
                                                "mean_serv": d.loc[d.SERV == 1, "Y"].mean(), "share_serv": d.SERV.mean(),
                                                "households": d.hh.nunique()})
            log(f"T1 {s} {y} ({yrs}): N {n:,}, G {G}: SERV {est.loc['SERV', 'coef']:+.2f} "
                f"({est.loc['SERV', 'se']:.2f}) [{est.loc['SERV', 'p_wcb']:.3f}]")
    # T2: where migrants work (weighted shares), T3: LPM of sector of work on migrant status
    for s, q in samples.items():
        q = q.dropna(subset=["mig", "group"])
        yrs = "/".join(str(v) for v in sorted(q.year.unique()))
        for m, g in q.groupby("mig"):
            w = g.weight
            for k in GROUPS:
                ROWS.append({"table": "T2", "sample": s, "outcome": k, "term": m, "coef": 100 * (g[k] * w).sum() / w.sum(),
                             "obs": len(g), "pop_share": 100 * w.sum() / q.weight.sum(), "years": yrs})
        for k in GROUPS:
            est, n, G, xs, d, yrs = _run(q.assign(Y=100 * q[k]), "Y", ["RECENT", "LIFETIME"] + X_COLS,
                                         ["RECENT", "LIFETIME"])
            record("T3", s, k, est, n, G, xs, {"years": yrs, "mean_native": d.loc[(d.RECENT == 0) & (d.LIFETIME == 0), "Y"].mean()})
            log(f"T3 {s} {k}: RECENT {est.loc['RECENT', 'coef']:+.2f} [{est.loc['RECENT', 'p_wcb']:.3f}], "
                f"LIFETIME {est.loc['LIFETIME', 'coef']:+.2f} [{est.loc['LIFETIME', 'p_wcb']:.3f}]")
    # T4: services-subsistence gap by migrant status
    for s, q in samples.items():
        q = q[q.group.isin(["SERV", "SUBS"])].dropna(subset=["mig"]).copy()
        q["SERV"] = (q.group == "SERV").astype(float)
        q["SERV_x_RECENT"], q["SERV_x_LIFETIME"] = q.SERV * q.RECENT, q.SERV * q.LIFETIME
        foc = ["SERV", "RECENT", "LIFETIME", "SERV_x_RECENT", "SERV_x_LIFETIME"]
        for y in ("H", "E"):
            est, n, G, xs, d, yrs = _run(q, y, foc + X_COLS, foc)
            record("T4", s, y, est, n, G, xs, {"years": yrs, "mean_subs": d.loc[d.SERV == 0, y].mean(),
                                                "share_serv": d.SERV.mean()})
            log(f"T4 {s} {y} ({yrs}): " + ", ".join(f"{t} {est.loc[t, 'coef']:+.2f} [{est.loc[t, 'p_wcb']:.3f}]" for t in foc))
    P.TABLES_REG.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


# ---------------------------------------------------------------- tables
def _st(p):
    return "" if pd.isna(p) else "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def _cells(r, d=2):
    if r is None:
        return "", "", ""
    p = "" if pd.isna(r.p_wcb) else f"[{r.p_wcb:.3f}]"
    return f"{r.coef:.{d}f}{_st(r.p_wcb)}", f"({r.se:.{d}f})", p


def _get(res, table, sample, outcome, term=None):
    q = res[(res.table == table) & (res["sample"] == sample) & (res.outcome == outcome)]
    if term is not None:
        q = q[q.term == term]
    return q.iloc[0] if len(q) else None


def _block(res, table, cols, terms, labels, d=2, pval=True):
    lines = []
    for t, lab in zip(terms, labels):
        cs = [_cells(_get(res, table, s, o, t), d) for s, o in cols]
        for i in range(3 if pval else 2):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    return lines


def _foot(res, table, cols, items):
    return [f"{name} & " + " & ".join(f(_get(res, table, s, o)) for s, o in cols) + r" \\" for name, f in items]


def _wrap(caption, eq, ncol, head, body, notes):
    return ([r"\begin{table}[p]\centering\footnotesize", rf"\caption{{{caption}}}", r"\begin{threeparttable}",
             rf"\begin{{tabular}}{{l{'c' * ncol}}}", r"\toprule",
             rf"\multicolumn{{{ncol + 1}}}{{c}}{{{eq}}} \\", r"\midrule"] + head + [r"\midrule"] + body +
            [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize", rf"\item \textit{{Notes:}} {notes}",
             r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}"])


COMMON = (r"Labour Force Survey, residents aged 16--64 outside Kigali City, one interview per person and year (first "
          r"visit). OLS, unweighted, district $\times$ year fixed effects. Standard errors clustered by primary sampling "
          r"unit (PSU) in parentheses; wild cluster restricted bootstrap p-values (Webb weights, 999 draws) in brackets "
          r"for the focal terms; stars use the bootstrap p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")
XLAB = {"female": "Female", "urban": "Urban", **{f"age_{a}": f"Age {a}" for a in AGE_LABELS},
        "edu_none": "Education: none", "edu_lower_sec": "Education: lower secondary",
        "edu_upper_sec": "Education: upper secondary", "edu_tertiary": "Education: tertiary",
        "edu_not_stated": "Education: not stated"}
XNOTE = r"Omitted categories: male, rural, age 25--29, primary education. "


def section_tex():
    res = pd.read_csv(RESULTS)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.6in,landscape]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb}", r"\begin{document}"]
    xs = [x for x in X_COLS]

    # T1
    cols = [("main", "H"), ("all", "H"), ("main", "E"), ("all", "E")]
    head = [r" & \multicolumn{2}{c}{Housing index $H_i$ (0--100)} & \multicolumn{2}{c}{Electric lighting $E_i$ (0/100)} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            " & " + " & ".join(_get(res, "T1", s, o).years for s, o in cols) + r" \\",
            " & (1) & (2) & (3) & (4) \\\\"]
    body = _block(res, "T1", cols, ["SERV"], [r"Services worker $S_i$"])
    body += _block(res, "T1", cols, xs, [XLAB[x] for x in xs], pval=False)
    body += [r"\midrule"] + _foot(res, "T1", cols, [
        ("Mean $Y$, subsistence producers", lambda r: f"{r.mean_subs:.1f}"),
        ("Mean $Y$, services workers", lambda r: f"{r.mean_serv:.1f}"),
        ("Share services", lambda r: f"{r.share_serv:.3f}"),
        ("Persons (observations)", lambda r: f"{int(r.obs):,}"), ("Households", lambda r: f"{int(r.households):,}"),
        ("PSUs (clusters)", lambda r: f"{int(r.clusters):,}")])
    out += _wrap("Services Workers and Subsistence Producers: Housing and Electricity (T1)",
                 r"$Y_i=\alpha_{d(i)t}+\beta S_i+X_i'\gamma+\varepsilon_i$", 4, head, body,
                 COMMON + r"Sample: services workers (employed, main job in ISIC G--U, any status in employment) and "
                 r"subsistence producers with no market job (NISR subsistence foodstuff producer flag, not employed). "
                 r"$S_i=1$ for services. $H_i$: 100 $\times$ mean of four household indicators: brick, block or stone "
                 r"wall; improved floor; improved water; flush toilet or pit latrine with slab (the Census index uses "
                 r"sole household use for the toilet; the LFS does not ask). $H$ is asked in 2017 and 2021--2023 only. "
                 r"$E_i$: 100 if the main lighting source is grid or distributor electricity. Both outcomes are "
                 r"household-level. " + XNOTE)
    out.append(r"\clearpage")

    # T1 components (main sample, H years)
    cols = [("main", "wall_brick"), ("main", "improved_floor"), ("main", "improved_water"), ("main", "toilet_slab"),
            ("main", "H")]
    head = [r" & Brick wall & Improved floor & Improved water & Toilet with slab & Index $H$ \\",
            " & (1) & (2) & (3) & (4) & (5) \\\\"]
    body = _block(res, "T1", cols, ["SERV"], [r"Services worker $S_i$"])
    body += [r"\midrule"] + _foot(res, "T1", cols, [
        ("Mean $Y$, subsistence producers", lambda r: f"{r.mean_subs:.1f}"),
        ("Mean $Y$, services workers", lambda r: f"{r.mean_serv:.1f}"),
        ("Years", lambda r: r.years), ("Persons (observations)", lambda r: f"{int(r.obs):,}"),
        ("PSUs (clusters)", lambda r: f"{int(r.clusters):,}"), ("District $\\times$ year FE, $X_i$", lambda r: "Yes")])
    out += _wrap("Housing Components: Services Workers vs Subsistence Producers (T1, components)",
                 r"$100\cdot\mathbf{1}[\text{component}_i]=\alpha_{d(i)t}+\beta S_i+X_i'\gamma+\varepsilon_i$", 5, head,
                 body, COMMON + r"As Table T1, columns (1), with each housing component (0/100) as the outcome.")
    out.append(r"\clearpage")

    # T2 descriptive
    for s in ("main", "all"):
        yrs = res[(res.table == "T2") & (res["sample"] == s)].years.iloc[0]
        head = [r" & " + " & ".join(GROUP_LAB[k] for k in GROUPS) + r" & Persons & Share of adults \\",
                " & (1) & (2) & (3) & (4) & (5) & (6) \\\\"]
        body = []
        for m, lab in (("NATIVE", "Natives"), ("LIFETIME", "Lifetime migrants (not recent)"),
                       ("RECENT", "Recent migrants ($\\leq$5 years)")):
            q = res[(res.table == "T2") & (res["sample"] == s) & (res.term == m)].set_index("outcome")
            body.append(f"{lab} & " + " & ".join(f"{q.loc[k, 'coef']:.1f}" for k in GROUPS) +
                        f" & {int(q.obs.iloc[0]):,} & {q.pop_share.iloc[0]:.1f} \\\\")
        out += _wrap(f"Where Migrants Work, {yrs} (T2)", r"Weighted percent of each migrant group in each activity", 6,
                     head, body,
                     r"Labour Force Survey, residents aged 16--64 outside Kigali City, one interview per person and "
                     r"year. Shares weighted by LFS sampling weights; rows sum to 100. Recent migrant: moved into the "
                     r"current district from another district or from abroad within the last five years. Lifetime "
                     r"migrant: not recent, born in another district or abroad. Native: not recent, born in the current "
                     r"district. Services: employed, main job ISIC G--U. Market farming: employed, main job ISIC A. "
                     r"Subsistence only: subsistence foodstuff producer with no market job. Other: industry and "
                     r"construction, unemployed, out of the labour force.")
    out.append(r"\clearpage")

    # T3
    cols = [(s, k) for s in ("main", "all") for k in GROUPS]
    head = [r" & \multicolumn{4}{c}{" + _get(res, "T3", "main", "SERV").years + r"} & \multicolumn{4}{c}{" +
            _get(res, "T3", "all", "SERV").years + r"} \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(GROUP_LAB[k] for _, k in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = _block(res, "T3", cols, ["RECENT", "LIFETIME"], ["Recent migrant", "Lifetime migrant"])
    body += _block(res, "T3", cols, xs, [XLAB[x] for x in xs], pval=False)
    body += [r"\midrule"] + _foot(res, "T3", cols, [
        ("Mean $Y$, natives", lambda r: f"{r.mean_native:.1f}"),
        ("Persons (observations)", lambda r: f"{int(r.obs):,}"), ("PSUs (clusters)", lambda r: f"{int(r.clusters):,}")])
    out += _wrap("Migrant Status and Activity, Linear Probability Models (T3)",
                 r"$100\cdot\mathbf{1}[G_i=k]=\alpha_{d(i)t}+\rho_R\,\text{Recent}_i+\rho_L\,\text{Lifetime}_i+X_i'\gamma+\varepsilon_i$",
                 8, head, body,
                 COMMON + r"All residents aged 16--64 with a known migrant status. Natives omitted. Activities as in "
                 r"Table T2; the four outcomes sum to 100 for each person. " + XNOTE)
    out.append(r"\clearpage")

    # T4
    cols = [("main", "H"), ("all", "H"), ("main", "E"), ("all", "E")]
    head = [r" & \multicolumn{2}{c}{Housing index $H_i$} & \multicolumn{2}{c}{Electric lighting $E_i$} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            " & " + " & ".join(_get(res, "T4", s, o).years for s, o in cols) + r" \\", " & (1) & (2) & (3) & (4) \\\\"]
    foc = ["SERV", "RECENT", "LIFETIME", "SERV_x_RECENT", "SERV_x_LIFETIME"]
    body = _block(res, "T4", cols, foc, [r"Services worker $S_i$", "Recent migrant $R_i$", "Lifetime migrant $L_i$",
                                         r"$S_i\times R_i$", r"$S_i\times L_i$"])
    body += _block(res, "T4", cols, xs, [XLAB[x] for x in xs], pval=False)
    body += [r"\midrule"] + _foot(res, "T4", cols, [
        ("Mean $Y$, subsistence producers", lambda r: f"{r.mean_subs:.1f}"),
        ("Share services", lambda r: f"{r.share_serv:.3f}"),
        ("Persons (observations)", lambda r: f"{int(r.obs):,}"), ("PSUs (clusters)", lambda r: f"{int(r.clusters):,}")])
    out += _wrap("Services--Subsistence Gap by Migrant Status (T4)",
                 r"$Y_i=\alpha_{d(i)t}+\beta S_i+\rho_RR_i+\rho_LL_i+\pi_RS_iR_i+\pi_LS_iL_i+X_i'\gamma+\varepsilon_i$",
                 4, head, body,
                 COMMON + r"Sample as Table T1, restricted to persons with a known migrant status (migration is not "
                 r"asked in 2017). $\beta$: services--subsistence gap among natives. $\pi_R$, $\pi_L$: how much larger "
                 r"the gap is for recent and lifetime migrants. " + XNOTE)
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n")
    log(f"-> {TEX}")


EXPOSURE = P.HARM_DISTRICT / "district-park-exposure-border.csv"
PROX_RESULTS = P.TABLES_REG / "lewis_lfs_proximity.csv"
PROX_TEX = ROOT / "docs" / "lewis_lfs_proximity_tables.tex"


def section_prox():
    e = pd.read_csv(EXPOSURE)
    e["Exp_any"] = 10 * e[[f"pop_share_{k}_2012" for k in ("volcanoes", "akagera", "nyungwe", "gishwati_mukura")]].sum(axis=1)
    e["Exp_tour"] = 10 * e[[f"pop_share_{k}_2012" for k in ("volcanoes", "akagera", "nyungwe")]].sum(axis=1)
    p = pd.read_parquet(EXTRACT).merge(e[["district_id", "Exp_any", "Exp_tour"]], on="district_id", how="left",
                                       validate="m:1")
    assert p.Exp_any.notna().all()
    rows = []

    def run(q, y, xs, test):
        q = q.dropna(subset=[y] + xs).copy()
        q["dyr"] = q.district_id.astype(str) + "_" + q.year.astype(str)
        xs = [x for x in xs if q[x].std() > 0]
        est, n, G = fe_ols(q, y, xs, ["dyr"], "district_id", test=test)
        return est, n, G, xs, q

    samples = {"main": p[p.year.isin(MAIN)], "all": p}
    for s, q0 in samples.items():
        q = q0[q0.group.isin(["SERV", "SUBS"])].copy()
        q["SERV"] = (q.group == "SERV").astype(float)
        for ex in ("any", "tour"):
            q["S_x_Exp"] = q.SERV * q[f"Exp_{ex}"]
            for y in ("H", "E"):
                est, n, G, xs, d = run(q, y, ["SERV", "S_x_Exp"] + X_COLS, ["SERV", "S_x_Exp"])
                yrs = "/".join(str(v) for v in sorted(d.year.unique()))
                for t in xs:
                    rows.append({"table": "T5", "sample": s, "exposure": ex, "outcome": y, "term": t, **est.loc[t].to_dict(),
                                 "obs": n, "clusters": G, "years": yrs, "mean_subs": d.loc[d.SERV == 0, y].mean(),
                                 "exp_mean_exposed": d.drop_duplicates("district_id").query(f"Exp_{ex} > 0")[f"Exp_{ex}"].mean()})
                log(f"T5 {s} {ex} {y}: SERV {est.loc['SERV', 'coef']:+.2f}, S x Exp {est.loc['S_x_Exp', 'coef']:+.2f} "
                    f"({est.loc['S_x_Exp', 'se']:.2f}) [{est.loc['S_x_Exp', 'p_wcb']:.3f}]")
        q = q0.dropna(subset=["mig", "group"]).copy()
        q["R_x_Exp"], q["L_x_Exp"] = q.RECENT * q.Exp_any, q.LIFETIME * q.Exp_any
        foc = ["RECENT", "LIFETIME", "R_x_Exp", "L_x_Exp"]
        for k in GROUPS:
            est, n, G, xs, d = run(q.assign(Y=100 * q[k]), "Y", foc + X_COLS, foc)
            yrs = "/".join(str(v) for v in sorted(d.year.unique()))
            for t in xs:
                rows.append({"table": "T6", "sample": s, "exposure": "any", "outcome": k, "term": t, **est.loc[t].to_dict(),
                             "obs": n, "clusters": G, "years": yrs,
                             "mean_native": d.loc[(d.RECENT == 0) & (d.LIFETIME == 0), "Y"].mean()})
            log(f"T6 {s} {k}: " + ", ".join(f"{t} {est.loc[t, 'coef']:+.2f} [{est.loc[t, 'p_wcb']:.3f}]" for t in foc))
    res = pd.DataFrame(rows)
    res.to_csv(PROX_RESULTS, index=False)
    log(f"-> {PROX_RESULTS}")
    # tables
    note = (r"Labour Force Survey, residents aged 16--64 outside Kigali City, one interview per person and year. OLS, "
            r"unweighted, district $\times$ year fixed effects. $Exp_d$: share of the district's 2012 Census population "
            r"living in sectors adjacent to a park, in units of 10 percentage points (any: the four parks; tourism: "
            r"Volcanoes, Akagera, Nyungwe); 14 of 27 districts have any exposure. $Exp_d$ itself is absorbed by the "
            r"fixed effects. Standard errors clustered by district (27) in parentheses; wild cluster restricted "
            r"bootstrap p-values (Webb, 9,999 draws) in brackets; stars use them: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. "
            + XNOTE)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.6in,landscape]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb}", r"\begin{document}"]
    res = res.rename(columns={"sample": "sample"})

    def g(t, s, ex, o, term=None):
        q = res[(res.table == t) & (res["sample"] == s) & (res.exposure == ex) & (res.outcome == o)]
        if term is not None:
            q = q[q.term == term]
        return q.iloc[0] if len(q) else None

    def blk(t, cols, terms, labels, pval=True):
        lines = []
        for term, lab in zip(terms, labels):
            cs = [_cells(g(t, *c, term)) for c in cols]
            for i in range(3 if pval else 2):
                lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
        return lines

    def foot(t, cols, items):
        return [f"{nm} & " + " & ".join(fn(g(t, *c)) for c in cols) + r" \\" for nm, fn in items]

    cols = [(s, ex, y) for s in ("main", "all") for ex in ("any", "tour") for y in ("H", "E")]
    head = [r" & \multicolumn{4}{c}{2022--2025 (H: 2022--23)} & \multicolumn{4}{c}{All years} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(f"{y}, {'any park' if ex == 'any' else 'tourism'}" for _, ex, y in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = blk("T5", cols, ["SERV", "S_x_Exp"], [r"Services worker $S_i$", r"$S_i\times Exp_d$"])
    body += blk("T5", cols, X_COLS, [XLAB[x] for x in X_COLS], pval=False)
    body += [r"\midrule"] + foot("T5", cols, [("Mean $Y$, subsistence", lambda r: f"{r.mean_subs:.1f}"),
                                               ("Mean $Exp_d$, exposed districts", lambda r: f"{r.exp_mean_exposed:.2f}"),
                                               ("Years", lambda r: r.years), ("Persons", lambda r: f"{int(r.obs):,}"),
                                               ("Districts (clusters)", lambda r: f"{int(r.clusters)}")])
    out += _wrap("Services--Subsistence Gap and District Park Exposure (T5)",
                 r"$Y_i=\alpha_{d(i)t}+\beta S_i+\phi\,S_i\,Exp_d+X_i'\gamma+\varepsilon_i$", 8, head, body,
                 note + r"Sample and outcomes as Table T1 of the LFS tables. $\phi$: change in the services--subsistence "
                 r"gap per 10 pp more of the district's population living next to a park.")
    out.append(r"\clearpage")
    cols = [(s, "any", k) for s in ("main", "all") for k in GROUPS]
    head = [r" & \multicolumn{4}{c}{2022--2025} & \multicolumn{4}{c}{2018, 2021--2025} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}", " & " + " & ".join(GROUP_LAB[k] for _, _, k in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = blk("T6", cols, ["RECENT", "LIFETIME", "R_x_Exp", "L_x_Exp"],
               ["Recent migrant $R_i$", "Lifetime migrant $L_i$", r"$R_i\times Exp_d$", r"$L_i\times Exp_d$"])
    body += blk("T6", cols, X_COLS, [XLAB[x] for x in X_COLS], pval=False)
    body += [r"\midrule"] + foot("T6", cols, [("Mean $Y$, natives", lambda r: f"{r.mean_native:.1f}"),
                                               ("Persons", lambda r: f"{int(r.obs):,}"),
                                               ("Districts (clusters)", lambda r: f"{int(r.clusters)}")])
    out += _wrap("Where Migrants Work and District Park Exposure (T6)",
                 r"$100\cdot\mathbf{1}[G_i=k]=\alpha_{d(i)t}+\rho_RR_i+\rho_LL_i+\psi_RR_iExp_d+\psi_LL_iExp_d+X_i'\gamma+\varepsilon_i$",
                 8, head, body, note + r"Migrant groups and activities as Tables T2--T3; natives omitted. $\psi$: how "
                 r"much more (less) likely migrants are to be in activity $k$, relative to natives, per 10 pp exposure "
                 r"(any park).")
    out.append(r"\end{document}")
    PROX_TEX.write_text("\n".join(out) + "\n")
    log(f"-> {PROX_TEX}")


SECTIONS = {"build": section_build, "reg": section_reg, "tex": section_tex, "prox": section_prox}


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
