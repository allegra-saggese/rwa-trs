"""
lewis_labour_supply.py -- is labour supply to the modern (services) sector elastic? A test of Lewis (1954), claim C.

Lewis predicts that a rise in modern-sector demand raises modern-sector employment while the modern-sector wage
stays flat, because the traditional sector holds a reserve of labour at a fixed wage. A neoclassical labour market
predicts that both employment and the wage rise. Park tourism is the demand shifter: districts with more of their
population next to a national park are more exposed to year-to-year swings in that park's visitor numbers (strong
growth 2017-2019, a collapse in 2020-2021 with COVID, recovery from 2022).

Unit: Labour Force Survey (LFS), district x year, the 27 districts outside Kigali City. LFS geography stops at the
district, so this is the finest level at which wages and employment are both observed.

Demand shifter (shift-share):
    Z_dt = sum_p E_pd ln V_pt,   p in {Volcanoes, Akagera, Nyungwe}
  E_pd = share of district d's 2012 Census population living in sectors adjacent to park p (fixed, pre-sample);
  V_pt = visitors to park p in year t (NISR Tourism Expenditure Survey tables, park_visitors_by_park.csv).
  Gishwati-Mukura has no visitor series and gets no exposure; its districts act as comparisons.
  Main sample 2017-2023, the years with visits by park. Robustness ("all years", 2017-2025): Z_dt = E_d ln V_t, with
  E_d the three-park total and V_t national park visits, which run to 2025.

Regressions (both with district and year fixed effects; a 1-unit rise in Z is a fully exposed district (E = 1) facing
a 1 log-point rise in visits; the COVID collapse lowered Z by about 0.3 in the average exposed district):
  employment  ln N_gdt = a_d + g_t + b_N Z_dt + l ln adults_dt + e     (district-year; N = LFS-weighted workers in
                                                                        group g, main job; adults = 16+)
  wage        ln w_idt = a_d + g_t + b_w Z_dt + X_i k + e               (person level: employees aged 16-64 in group g
                                                                        with positive monthly cash income; X = female,
                                                                        age bands, education level)
  Groups g: services (ISIC Rev. 4 sections G-U), tourism (I and R, a subset of services), non-farm (B-U), farm (A).
  Lewis: b_N > 0 with b_w = 0 for services; and no rise in the farm wage (claim A).
  Inverse supply elasticity psi = b_w / b_N (services): the % wage rise needed for a 1% rise in employment. psi = 0
  under Lewis. Confidence interval from a pairs cluster bootstrap over districts (both regressions resampled together).

Wage measure: lfs_monthly_cash_income ("monthly income in cash of employees", NISR derived). It is missing in the 2019
and 2021 files, so the wage regressions use 2017, 2018, 2020, 2022, 2023 (main) and also 2024, 2025 (all years).
Trimmed at the 1st and 99th percentile within year. Monthly income mixes the daily wage and days worked; hours are
missing in 2020, so an hourly wage is not used.

Inference: standard errors clustered by district (27); wild cluster restricted bootstrap p-values (Webb weights,
9,999 draws; helpers/regression.py::fe_ols). Only 12 districts have any three-park exposure, so read p-values with
that in mind (14 counting Gishwati-Mukura, which has no visitor series). Descriptive: Z is not randomly assigned; park-adjacent districts differ in trend for other reasons
(e.g. COVID also hit tourism-heavy districts through channels other than park visits).

Sections (python micro-analysis/lewis/lewis_labour_supply.py --list)
  panel   build the district-year panel and the employee wage file from the harmonised LFS
  reg     run the employment and wage regressions, the psi bootstrap, and write the tables

Outputs
  data/harmonized/district/district-lfs-lewis-panel.csv     district x year: workers by group, adults, Z
  data/harmonized/extracts/lfs_lewis_employees.csv           employee wage file
  output/tables/regressions/lewis_labour_supply.csv          every coefficient
  micro-analysis/latex/lewis_labour_supply_tables.tex                        AER layout (compile with pdflatex)

Usage
    python micro-analysis/lewis/lewis_labour_supply.py
    python micro-analysis/lewis/lewis_labour_supply.py --only reg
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
import paths as P  # noqa: E402
import aer_tex  # noqa: E402  (stars, coefficient cells, table environments)
from regression import fe_ols  # noqa: E402

LFS = P.NISR / "Labour-Force-Survey-LFS" / "4_Harmonized" / "H_LFS_person.dta"
EXPOSURE = P.HARM_DISTRICT / "district-park-exposure-border.csv"
VISITS = P.tourism("park_visitors_by_park.csv")
PANEL = P.HARM_DISTRICT / "district-lfs-lewis-panel.csv"
EMPLOYEES = P.HARM_EXTRACTS / "lfs_lewis_employees.csv"
RESULTS = P.TABLES_REG / "lewis_labour_supply.csv"
TEX = P.REPO_LATEX / "lewis_labour_supply_tables.tex"

KIGALI = {11, 12, 13}
PARKS = ["volcanoes", "akagera", "nyungwe"]
MAIN_YEARS = range(2017, 2024)       # visits by park end in 2023
ALL_YEARS = range(2017, 2026)
EXPOSURE_WAVE = 2012                 # Census wave for the population shares (pre-sample)
GROUPS = {                           # harmonised ISIC Rev. 4 section codes (lfs_industry_isic: 1 = A ... 21 = U)
    "serv": ("Services", set(range(7, 22))),
    "tour": ("Tourism", {9, 18}),
    "nonfarm": ("Non-farm", set(range(2, 22))),
    "farm": ("Farm", {1}),
}
AGE_BANDS = [16, 25, 35, 45, 55, 65]  # 16-24, 25-34 (omitted), 35-44, 45-54, 55-64
B_PSI = 999                           # pairs cluster bootstrap draws for psi
ROWS = []


def log(msg):
    print(f"[lewis] {msg}", flush=True)


# ---------------------------------------------------------------- panel
def exposure() -> pd.DataFrame:
    """E_pd for the three parks with visitor series, and their total E_d."""
    e = pd.read_csv(EXPOSURE)
    out = e[["district_id"]].copy()
    for p in PARKS:
        out[f"E_{p}"] = e[f"pop_share_{p}_{EXPOSURE_WAVE}"]
    out["E"] = out[[f"E_{p}" for p in PARKS]].sum(axis=1)
    return out


def shifter(years) -> pd.DataFrame:
    """Z_dt (park-specific, main) and Z_total_dt (three-park exposure x national visits, all years)."""
    v = pd.read_csv(VISITS).set_index("year")
    e = exposure()
    rows = []
    for t in years:
        z = sum(e[f"E_{p}"] * np.log(v.loc[t, p]) for p in PARKS) if t in MAIN_YEARS else np.nan
        rows.append(pd.DataFrame({"district_id": e.district_id, "year": t, "Z": z,
                                  "Z_total": e.E * np.log(v.loc[t, "total"]), "E": e.E}))
    return pd.concat(rows, ignore_index=True)


def section_panel():
    cols = ["lfs_year", "lfs_district", "lfs_weight", "lfs_age", "lfs_sex", "lfs_education_level", "lfs_employed",
            "lfs_industry_isic", "lfs_employment_status", "lfs_monthly_cash_income"]
    d, _ = pyreadstat.read_dta(str(LFS), usecols=cols)
    d = d.rename(columns={"lfs_year": "year", "lfs_district": "district_id"})
    d = d[(d.lfs_age >= 16) & ~d.district_id.isin(KIGALI)].copy()
    log(f"LFS adults 16+ outside Kigali: {len(d):,} records, {d.district_id.nunique()} districts, "
        f"years {d.year.min()}-{d.year.max()}")

    # District-year workers by group (main job), LFS-weighted. The LFS weight sums to the population in each year.
    worker = d.lfs_employed == 1
    agg = {"adults": d.lfs_weight.groupby([d.district_id, d.year]).sum()}
    for g, (_, codes) in GROUPS.items():
        w = d.lfs_weight.where(worker & d.lfs_industry_isic.isin(codes), 0.0)
        agg[f"N_{g}"] = w.groupby([d.district_id, d.year]).sum()
    panel = pd.DataFrame(agg).reset_index()
    panel = panel.merge(shifter(ALL_YEARS), on=["district_id", "year"], how="left", validate="1:1")
    panel["ln_adults"] = np.log(panel.adults)
    for g in GROUPS:
        panel[f"ln_N_{g}"] = np.log(panel[f"N_{g}"].where(panel[f"N_{g}"] > 0))
    P.check_writable(PANEL)
    panel.to_csv(PANEL, index=False)
    log(f"-> {PANEL} ({len(panel)} district-years)")

    # Employee wage file: employees (status 1, incl. paid apprentices) aged 16-64 with positive monthly cash income.
    e = d[(d.lfs_employment_status == 1) & (d.lfs_age < 65) & (d.lfs_monthly_cash_income > 0)].copy()
    lo = e.groupby("year").lfs_monthly_cash_income.transform(lambda s: s.quantile(0.01))
    hi = e.groupby("year").lfs_monthly_cash_income.transform(lambda s: s.quantile(0.99))
    n0 = len(e)
    e = e[(e.lfs_monthly_cash_income >= lo) & (e.lfs_monthly_cash_income <= hi)].copy()
    log(f"employees with cash income: {n0:,}; after 1-99 trim within year: {len(e):,}")
    e["ln_w"] = np.log(e.lfs_monthly_cash_income)
    e["female"] = (e.lfs_sex == 2).astype(float)
    e["age_band"] = pd.cut(e.lfs_age, AGE_BANDS, right=False, labels=["16-24", "25-34", "35-44", "45-54", "55-64"])
    for b in ["16-24", "35-44", "45-54", "55-64"]:
        e[f"age_{b}"] = (e.age_band == b).astype(float)
    for k, lab in {0: "none", 2: "secondary", 3: "tertiary"}.items():   # primary (1) omitted
        e[f"educ_{lab}"] = (e.lfs_education_level == k).astype(float)
    e["educ_missing"] = e.lfs_education_level.isna().astype(float)
    for g, (_, codes) in GROUPS.items():
        e[f"in_{g}"] = e.lfs_industry_isic.isin(codes)
    e = e.merge(shifter(ALL_YEARS), on=["district_id", "year"], how="left", validate="m:1")
    keep = ["district_id", "year", "ln_w", "female", "lfs_industry_isic", "Z", "Z_total", "E"] + \
           [c for c in e.columns if c.startswith(("age_", "educ_", "in_"))]
    P.check_writable(EMPLOYEES)
    EMPLOYEES.parent.mkdir(parents=True, exist_ok=True)
    e[keep].to_csv(EMPLOYEES, index=False)
    log(f"-> {EMPLOYEES}; employees by year x group:\n"
        + e.groupby("year")[[f"in_{g}" for g in GROUPS]].sum().astype(int).to_string())


# ---------------------------------------------------------------- regressions
CONTROLS = ["female", "age_16-24", "age_35-44", "age_45-54", "age_55-64",
            "educ_none", "educ_secondary", "educ_tertiary", "educ_missing"]


def record(sample, kind, g, z, est, n, G, extra=None):
    r = est.loc[z]
    ROWS.append({"sample": sample, "kind": kind, "group": g, "label": GROUPS[g][0], "term": z,
                 "coef": r.coef, "se": r.se, "p_wcb": r.p_wcb, "obs": n, "clusters": G, **(extra or {})})
    log(f"  {sample:5s} {kind:4s} {GROUPS[g][0]:9s} b = {r.coef:+.3f} (se {r.se:.3f}) [p {r.p_wcb:.3f}]  N {n:,}")


def _fe_beta(df, y, xs, fes):
    """Coefficient on xs[0] from OLS with dummy fixed effects (used inside the psi bootstrap)."""
    D = pd.get_dummies(df[fes].astype(str), drop_first=True, dtype=float)
    X = np.column_stack([np.ones(len(df)), df[xs].values, D.values])
    return np.linalg.lstsq(X, df[y].values, rcond=None)[0][1]


def psi_bootstrap(panel, emp, z, seed=7):
    """Pairs cluster bootstrap of psi = b_w / b_N for services: resample districts with replacement, re-estimate both."""
    rng = np.random.default_rng(seed)
    ids = panel.district_id.unique()
    pg = {i: panel[panel.district_id == i] for i in ids}
    eg = {i: emp[emp.district_id == i] for i in ids}
    draws = []
    for _ in range(B_PSI):
        pick = rng.choice(ids, size=len(ids), replace=True)
        pb = pd.concat([pg[i].assign(cl=k) for k, i in enumerate(pick)])
        eb = pd.concat([eg[i].assign(cl=k) for k, i in enumerate(pick)])
        bN = _fe_beta(pb, "ln_N_serv", [z, "ln_adults"], ["cl", "year"])
        bw = _fe_beta(eb, "ln_w", [z] + CONTROLS, ["cl", "year"])
        draws.append((bN, bw))
    return np.array(draws)


def run_sample(sample, panel, emp, z, years, wage_years):
    p = panel[panel.year.isin(years)].dropna(subset=[z]).copy()
    log(f"{sample}: {len(p)} district-years, years {sorted(p.year.unique())}; "
        f"districts with exposure {int((p.groupby('district_id').E.first() > 0).sum())}")
    b = {}
    for g in GROUPS:
        est, n, G = fe_ols(p, f"ln_N_{g}", [z, "ln_adults"], ["district_id", "year"], "district_id", test=[z])
        record(sample, "emp", g, z, est, n, G)
        b[("emp", g)] = est.loc[z, "coef"]
    w = emp[emp.year.isin(wage_years)].dropna(subset=[z])
    for g in ("serv", "tour", "farm"):
        wg = w[w[f"in_{g}"]]
        ctrl = [c for c in CONTROLS if wg[c].nunique() > 1]   # e.g. no tourism employee lacks education data
        est, n, G = fe_ols(wg, "ln_w", [z] + ctrl, ["district_id", "year"], "district_id", test=[z])
        record(sample, "wage", g, z, est, n, G)
        b[("wage", g)] = est.loc[z, "coef"]

    # psi on the years where both are observed, so the two regressions use the same shocks.
    pw = p[p.year.isin(wage_years)]
    est_N, *_ = fe_ols(pw, "ln_N_serv", [z, "ln_adults"], ["district_id", "year"], "district_id", test=[z])
    bN = est_N.loc[z, "coef"]
    bw = b[("wage", "serv")]
    draws = psi_bootstrap(pw, w[w.in_serv], z)
    psi = draws[:, 1] / draws[:, 0]
    lo, hi = np.nanpercentile(psi, [5, 95])
    share_neg = np.mean(draws[:, 0] <= 0)
    ROWS.append({"sample": sample, "kind": "psi", "group": "serv", "label": "Services", "term": "b_w / b_N",
                 "coef": bw / bN, "se": np.nanstd(psi), "p_wcb": np.nan, "obs": len(pw), "clusters": pw.district_id.nunique(),
                 "ci90_lo": lo, "ci90_hi": hi, "b_N_wage_years": bN, "share_draws_bN_le_0": share_neg})
    log(f"  {sample} psi = b_w/b_N = {bw:+.3f}/{bN:+.3f} = {bw / bN:+.3f}; 90% CI [{lo:+.3f}, {hi:+.3f}]; "
        f"draws with b_N <= 0: {share_neg:.1%}")


def scale_note(panel):
    """How large is a typical shock? Mean change in Z, 2019 -> 2020, among exposed districts."""
    p = panel[panel.E > 0].pivot(index="district_id", columns="year", values="Z")
    dz = (p[2020] - p[2019]).mean()
    log(f"scale: mean change in Z 2019 -> 2020 across exposed districts = {dz:+.3f}")
    return dz


def section_reg():
    panel = pd.read_csv(PANEL)
    emp = pd.read_csv(EMPLOYEES)
    for g in GROUPS:
        emp[f"in_{g}"] = emp[f"in_{g}"].astype(bool)
    dz = scale_note(panel)
    run_sample("main", panel, emp, "Z", MAIN_YEARS, [2017, 2018, 2020, 2022, 2023])
    run_sample("all", panel, emp, "Z_total", ALL_YEARS, [2017, 2018, 2020, 2022, 2023, 2024, 2025])
    # Without the COVID years: identification from differential park growth alone.
    run_sample("nocov", panel, emp, "Z", [2017, 2018, 2019, 2022, 2023], [2017, 2018, 2022, 2023])
    res = pd.DataFrame(ROWS)
    res["covid_dz_exposed_mean"] = dz
    P.TABLES_REG.mkdir(parents=True, exist_ok=True)
    res.to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")
    tex(res, dz)


# ---------------------------------------------------------------- table
def _cell(r):
    return f"{r.coef:.3f}{aer_tex.stars(r.p_wcb)}", f"({r.se:.3f})", f"[{r.p_wcb:.3f}]", f"{int(r.obs):,}"


def tex(res, dz):
    cols = [("emp", "serv"), ("emp", "tour"), ("emp", "nonfarm"), ("emp", "farm"),
            ("wage", "serv"), ("wage", "tour"), ("wage", "farm")]
    head = " & ".join(f"({i + 1})" for i in range(len(cols)))
    lab = " & ".join(GROUPS[g][0] for _, g in cols)
    lines = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.8in,landscape]{geometry}",
             r"\usepackage{booktabs,threeparttable}", r"\begin{document}",
             r"\begin{table}[ht]\centering\small",
             r"\caption{Is Labour Supply to the Modern Sector Elastic? Employment and Wages on Park-Tourism Demand}",
             r"\begin{threeparttable}", r"\begin{tabular}{l" + "c" * len(cols) + "}", r"\toprule",
             r" & \multicolumn{4}{c}{ln workers (district-year)} & \multicolumn{3}{c}{ln monthly cash wage (employees)} \\",
             r"\cmidrule(lr){2-5}\cmidrule(lr){6-8}", f" & {lab} \\\\", f" & {head} \\\\", r"\midrule"]
    for sample, title, zlab in (("main", "Panel A. Park-specific visits, 2017--2023", r"$Z_{dt}=\sum_p E_{pd}\ln V_{pt}$"),
                                ("all", "Panel B. National park visits, 2017--2025", r"$E_d \ln V_t$"),
                                ("nocov", "Panel C. As Panel A, without 2020 and 2021", r"$Z_{dt}$")):
        lines.append(rf"\multicolumn{{{len(cols) + 1}}}{{l}}{{\textit{{{title}}}}} \\")
        cells = [_cell(res[(res["sample"] == sample) & (res.kind == k) & (res.group == g)].iloc[0]) for k, g in cols]
        for i, name in enumerate([zlab, "", "", "Observations"]):
            lines.append(f"{name} & " + " & ".join(c[i] for c in cells) + r" \\")
        ps = res[(res["sample"] == sample) & (res.kind == "psi")].iloc[0]
        lines.append(rf"\multicolumn{{{len(cols) + 1}}}{{l}}{{Inverse supply elasticity, services: "
                     rf"$\psi=b_w/b_N$ = {ps.coef:.3f}, 90\% CI [{ps.ci90_lo:.3f}, {ps.ci90_hi:.3f}]}} \\")
        lines.append(r"\addlinespace")
    lines += [r"\midrule",
              r"District and year FE & \multicolumn{7}{c}{Yes} \\",
              r"ln adults 16+ & \multicolumn{4}{c}{Yes} & \multicolumn{3}{c}{} \\",
              r"Worker controls & \multicolumn{4}{c}{} & \multicolumn{3}{c}{Yes} \\",
              r"Districts (clusters) & \multicolumn{7}{c}{27} \\",
              r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\footnotesize",
              r"\item \textit{Notes:} Labour Force Survey 2017--2025, 27 districts outside Kigali City. "
              r"$E_{pd}$ is the share of district $d$'s 2012 Census population living in sectors adjacent to park $p$ "
              r"(Volcanoes, Akagera, Nyungwe); $V_{pt}$ is visitors to park $p$ in year $t$; $E_d=\sum_p E_{pd}$ and "
              r"$V_t$ is total visits to the three parks. Columns (1)--(4): log LFS-weighted workers by industry of "
              r"main job (services ISIC G--U; tourism I and R; non-farm B--U; farm A), controlling for log adults. "
              r"Columns (5)--(7): person-level log monthly cash income of employees aged 16--64, trimmed at the 1st "
              r"and 99th percentiles within year, controlling for sex, age band and education; wages are not "
              r"recorded in 2019 and 2021. "
              + f"Across exposed districts $Z$ fell by {abs(dz):.2f} on average from 2019 to 2020. "
              r"$\psi$ uses the wage years only; its 90\% interval is a pairs cluster bootstrap over districts "
              rf"({B_PSI} draws). Standard errors clustered by district in parentheses; wild cluster restricted "
              r"bootstrap p-values (Webb weights, 9,999 draws) in brackets; stars use the bootstrap p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. "
              r"Lewis predicts $b_N>0$ with $b_w=0$ for services, and no response of the farm wage.",
              r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}", r"\end{document}"]
    TEX.write_text("\n".join(lines) + "\n")
    log(f"-> {TEX}")


SECTIONS = {"panel": section_panel, "reg": section_reg}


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
