"""
lewis_surplus_labour.py -- is there surplus labour on subsistence farms? (Lewis claim A: farm MPL ~ 0)

Test (Benjamin 1992 logic, applied to the surplus-labour question). Hold the land a household cultivates fixed. A
household with more working-age members puts more family labour on its farm. If the marginal product of that labour is
zero, output does not rise with it: the extra members raise farm labour input but not farm output, and consumption per
adult equivalent falls as the same output is shared among more people. If the marginal product is positive, output
rises with family size. No spatial design: households are compared within district.

Data: EICV5 (2016/17; main) and EICV4 (2013/14; replication), NISR cross-sections, raw modules in
  P.NISR / Household-Living-Conditions-EICV/1_Raw/EICV{4,5}_CS:
  person file (s1 demographics, s4 education), s6b (every job of every person: status, months, hours last 7 days),
  s7c parcels (area, cultivated), s7d large crops, s7e small crops, s7g agricultural expenditure, poverty file
  (NISR consumption aggregates).
Universe: households outside Kigali City (districts 11-13 dropped) that cultivated land in the last 12 months and report
  a positive crop harvest value.

Household variables
  N1664     members aged 16-64 (all listed household members; age 998 = don't know -> missing)
  Land      area of parcels cultivated in the last 12 months, ares (100 m2). EICV4 labels the variable "acres", but the
            median parcel (6 units) would then be 2.4 ha, four times a typical Rwandan holding: the unit is ares.
  Q         crop output value, RWF/year = sum over crops of the household's reported value of the ENTIRE harvest
            (EICV5 s7dq7, s7eq8; EICV4 s7dq11, s7eq9). Reported for sellers and non-sellers alike; for non-sellers
            the implied unit value matches the median sale price of the crop. Livestock is not included.
  Q_large   large crops (cereals, pulses, tubers, coffee) only: kg harvested x median sale price per kg of that crop in
            the district (crop national median where the district has fewer than 10 sellers). A quantity-based check
            on Q that does not use the household's own valuation.
  Lfam      family farm labour, person-months/year = sum over all members' own-farm jobs (status independent farmer or
            unpaid family farm worker) of months worked in that job (capped at 12).
  Hfam      family farm hours in the last 7 days, same jobs; 0 for a job not worked in the last 7 days; job-weeks above
            112 hours set to missing. Seasonal: depends on the interview week.
  Hired     spending on hired farm labour, RWF/year (s7g codes 5, wages not terracing, and 14, terracing wages).
  Inputs    all other agricultural spending in s7g (tools, seeds, fertiliser, pesticides, transport, storage, ...).
  C_own     own food consumption (poverty file exp16_2), RWF/year.
  C         total consumption (cons1); C_ae consumption per adult equivalent (cons1_ae).
  Off-farm  a member has a job with status wage farm, wage non-farm, independent non-farm, non-farm unpaid family
            worker or non-farm cooperative member. Off-farm months = sum of months in those jobs.
  Marketed share = (value of crops sold) / Q, capped at 1. Large crops: kg sold x price per kg; small crops: amount
            received, annualised by the reported time unit and capped at the crop's harvest value.
Demographic controls Z
  head female; head age and age^2/100; head education (some primary 1-5 years, primary complete 6, post-primary 7+;
  none omitted); members aged 0-15 and 65+ (counts); mean years of schooling of members aged 16-64; share female among
  members aged 16-64; urban.
  Years of schooling from the highest class attained: pre-primary or incomplete P1 = 0, P1-P6 = 1-6, post-primary
  and secondary 1-6 = 7-12, university 1-7 = 13-19; never attended = 0; don't know / missing = missing.

Samples
  FARM   every farm household in the universe.
  AGONLY FARM households in which no member has a NON-farm job (wage non-farm, independent non-farm, non-farm unpaid,
         non-farm cooperative). Members may work for wages on other farms. All household labour is in agriculture.
  SUBS   (main) FARM households in which no member has an off-farm job: all household work is on its own farm.
  SUBS25 SUBS households selling less than 25% of their harvest value.
  SUBS conditions on an outcome of household size (larger households are more likely to send someone off the farm), so
  FARM is reported alongside it, and table T4 looks at off-farm work directly.

Regressions (OLS, unweighted, district fixed effects, standard errors clustered by EICV sampling cluster (village);
wild cluster restricted bootstrap p-values, Webb weights, 999 draws, focal terms; 650-1,250 clusters depending on the
sample, so bootstrap and conventional inference agree):
  T1  Y_h = a_d + b ln N1664_h + l ln Land_h + Z_h'g + e_h,  Y in {ln Lfam, ln Hfam, ln Q, ln Q_large, ln C_own, ln C,
      ln C_ae};  sample SUBS
  T2  ln Q_h = a_d + a_L ln Lfam_h + l ln Land_h + Z_h'g [+ k ln(1 + Hired_h)] + e_h, sample SUBS;
      OLS, and 2SLS with ln N1664 as the instrument for ln Lfam (just identified; conventional cluster-robust SEs).
      Under surplus labour a_L = 0. Implied MPL = a_L x median(Q/Lfam), RWF per person-month.
  T3  T1's b for ln Lfam, ln Q, ln C_own, ln C_ae in FARM, AGONLY, SUBS, SUBS25
  T4  FARM: Y in {100 x 1[any off-farm job], ln(1 + off-farm person-months)} on the T1 right-hand side
  T5  descriptive: persons 16-64 in FARM households with an off-farm job -- share also on the own farm, off-farm job
      as main activity, off-farm months, hours last 7 days, age, absence for work. By type: farm wage only / any non-farm.
  T6  T2 in FARM and AGONLY by 2SLS, without and with controls for off-farm person-months ln(1 + Loff), purchased
      non-labour inputs ln(1 + Inputs) and hired labour: the channels by which members working elsewhere can affect the
      farm (time off the farm; cash for inputs). These controls are outcomes of N: robustness only.
  T7  person level, members 16-64 of FARM households:
      Y_i = a_d + b ln N1664_h + f young_i + p young_i x ln N1664_h + l ln Land_h + t1 female_i + t2 school_i + Z_h'g + e_i
      Y in {100 x off-farm job, 100 x away >= 1 month in last 12 for seasonal work or working away}; young = 16-29.
      Only current members are observed: permanent out-migrants are not in the roster.
  T0  descriptive means by sample (unweighted)

Sections (python micro-analysis/lewis_surplus_labour.py --list)
  build   household extract -> data/harmonized/extracts/eicv_lewis_households.parquet; persons 16-64 in those
          households -> data/harmonized/extracts/eicv_lewis_persons.parquet
  reg     T0-T7 -> output/tables/regressions/lewis_surplus_labour.csv
  tex     docs/lewis_surplus_labour_tables.tex (AER layout; compile with pdflatex)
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
from regression import fe_ols, fe_matrix, _resid  # noqa: E402

EICV = P.NISR / "Household-Living-Conditions-EICV/1_Raw"
EXTRACT = P.HARM_EXTRACTS / "eicv_lewis_households.parquet"
EXTRACT_P = P.HARM_EXTRACTS / "eicv_lewis_persons.parquet"
RESULTS = P.TABLES_REG / "lewis_surplus_labour.csv"
TEX = ROOT / "docs" / "lewis_surplus_labour_tables.tex"

KIGALI = {11, 12, 13}
B_DRAWS = 999
OWN_FARM = {4, 5}                 # independent farmer, unpaid family farm worker
OFF_FARM = {1, 2, 3, 6, 8}        # wage farm, wage non-farm, independent non-farm, non-farm unpaid, non-farm coop
HIRED_CODES = {5, 14}             # hired labour wages (not terracing), terracing wages
ABSENT_WORK = {2, 3}              # reason for absence: seasonal work, working away
UNIT_PER_YEAR = {1: 52, 2: 12, 3: 4, 4: 1}

# Round-specific variable names (the two rounds use the same questionnaire with renumbered items).
ROUNDS = {
    "EICV5": dict(dir="EICV5_CS", label="EICV5 (2016/17)",
                  person="EICV5_CS_cs_s1_s2_s3_s4_s6a_s6e_person.dta",
                  jobs="EICV5_CS_cs_s6b_employement_6c_salaried_s6d_business.dta",
                  parcels="EICV5_CS_cs_s7c_parcels.dta", large="EICV5_CS_cs_s7d_large_crop.dta",
                  small="EICV5_CS_cs_s7e_small_crop.dta", agexp="EICV5_CS_cs_s7g_expenditure_agriculture.dta",
                  pov="EICV5_CS_eicv5_poverty_file.dta",
                  months="s6bq5", worked7="s6bq7", hours="s6bq10", cultivated="s7cq10", mainjob="s6bq6",
                  crop="crop", l_kg="s7dq3", l_val="s7dq7", l_sold=[("s7dq5", "s7dq6")], l_price="s7dq6",
                  l_sold_kg="s7dq5",
                  s_val="s7eq8", s_sale="s7eq7", s_unit="s7eq6b"),
    "EICV4": dict(dir="EICV4_CS", label="EICV4 (2013/14)",
                  person="EICV4_CS_cs_s1_s2_s3_s4_s6a_s6e_s6f_person.dta",
                  jobs="EICV4_CS_cs_s6b_employement_6c_salaried_s6d_business.dta",
                  parcels="EICV4_CS_cs_s7c_parcels.dta", large="EICV4_CS_cs_s7d_large_crop.dta",
                  small="EICV4_CS_cs_s7e_small_crop.dta", agexp="EICV4_CS_cs_s7g_expenditure_agriculture.dta",
                  pov="EICV4_CS_eicv4_poverty_file.dta",
                  months="s6bq6", worked7="s6bq8", hours="s6bq10", cultivated="s7cq8", mainjob="s6bq7",
                  crop="s7dq2", l_kg="s7dq3", l_val="s7dq11", l_sold=[("s7dq6", "s7dq7"), ("s7dq9", "s7dq10")],
                  l_price="s7dq7", l_sold_kg="s7dq6",
                  s_val="s7eq9", s_sale="s7eq7", s_unit="s7eq6b"),
}
MISSING_CODES = {99999, 999999, 9999999, 99999999}

HEAD_EDU = ("some_primary", "primary", "post_primary")       # none omitted
Z_COLS = (["head_female", "head_age", "head_age2"] + [f"head_edu_{e}" for e in HEAD_EDU] +
          ["n_0_15", "n_65p", "adult_school", "share_female_1664", "urban"])
ZLAB = {"head_female": "Head female", "head_age": "Head age", "head_age2": r"Head age$^2$/100",
        "head_edu_some_primary": "Head: some primary (1--5 yrs)", "head_edu_primary": "Head: primary complete",
        "head_edu_post_primary": "Head: post-primary", "n_0_15": "Members aged 0--15", "n_65p": "Members aged 65+",
        "adult_school": "Mean schooling, members 16--64 (yrs)", "share_female_1664": "Share female, members 16--64",
        "urban": "Urban", "ln_hired": r"$\ln(1+\text{Hired labour spending})$"}
ROWS = []


def log(msg):
    print(f"[lewis-surplus] {msg}", flush=True)


def _read(rnd, key, cols):
    d, _ = pyreadstat.read_dta(str(EICV / ROUNDS[rnd]["dir"] / ROUNDS[rnd][key]), usecols=cols)
    return d


def _num(s):
    s = pd.to_numeric(s, errors="coerce")
    return s.where(~s.isin(MISSING_CODES))


def school_years(ever, cls):
    """Years of schooling from 'ever attended' (1/2) and the highest class attained (EICV codes)."""
    c = _num(cls)
    y = np.select([c.isin([1, 10]), c.between(11, 16), c.between(21, 26), c.between(31, 36), c.between(41, 47)],
                  [0, c - 10, c - 14, c - 24, c - 28], np.nan)
    y = pd.Series(y, index=cls.index)
    return y.where(~_num(ever).eq(2), 0.0)


def persons(rnd):
    p = _read(rnd, "person", ["hhid", "pid", "s1q1", "s1q2", "s1q3y", "s4aq1", "s4aq2", "s1q7", "s1q9"])
    p["absent_work"] = (p.s1q7.eq(1) & p.s1q9.isin(ABSENT_WORK)).astype(float)
    p["age"] = _num(p.s1q3y).where(lambda a: a < 998)
    p["female"] = p.s1q1.eq(2).astype(float)
    p["school"] = school_years(p.s4aq1, p.s4aq2)
    p["is_head"] = p.s1q2.eq(1)
    return p


def jobs(rnd):
    r = ROUNDS[rnd]
    j = _read(rnd, "jobs", ["hhid", "pid", "s6bq15", r["months"], r["worked7"], r["hours"], r["mainjob"]])
    j["main"] = j[r["mainjob"]].eq(1)
    j["worked7"] = j[r["worked7"]].eq(1)
    j["months"] = _num(j[r["months"]]).clip(upper=12)
    h = _num(j[r["hours"]])
    h = h.where(~j[r["worked7"]].eq(2), 0.0)           # job not worked in the last 7 days: 0 hours
    j["hours"] = h.where(h <= 112)
    j["own"] = j.s6bq15.isin(OWN_FARM)
    j["off"] = j.s6bq15.isin(OFF_FARM)
    j["nonfarm"] = j.s6bq15.isin(OFF_FARM - {1})
    return j


def crops(rnd, district):
    """Household crop output value (Q), large-crop output at median prices (Q_large) and marketed value."""
    r = ROUNDS[rnd]
    L = _read(rnd, "large", ["hhid", r["crop"], r["l_kg"], r["l_val"]] + [c for pr in r["l_sold"] for c in pr])
    L = L.rename(columns={r["crop"]: "crop"})
    L["kg"] = _num(L[r["l_kg"]]); L["val"] = _num(L[r["l_val"]])
    L["sold"] = sum(_num(L[k]).fillna(0) * _num(L[pz]).fillna(0) for k, pz in r["l_sold"])
    L["price"] = _num(L[r["l_price"]]).where(_num(L[r["l_sold_kg"]]) > 0)
    L = L.merge(district, on="hhid", how="left")
    # median sale price per kg: crop x district if >= 10 sellers, else crop national
    g = L.dropna(subset=["price"]).groupby(["crop", "district"]).price.agg(["median", "size"]).reset_index()
    g = g[g["size"] >= 10].rename(columns={"median": "p_cd"})[["crop", "district", "p_cd"]]
    n = L.dropna(subset=["price"]).groupby("crop").price.median().rename("p_c").reset_index()
    L = L.merge(g, on=["crop", "district"], how="left").merge(n, on="crop", how="left")
    L["q_large"] = L.kg * L.p_cd.fillna(L.p_c)
    L["sold"] = np.minimum(L.sold, L.val)
    S = _read(rnd, "small", ["hhid", r["s_val"], r["s_sale"], r["s_unit"]])
    S["val"] = _num(S[r["s_val"]])
    S["sold"] = np.minimum(_num(S[r["s_sale"]]).fillna(0) * S[r["s_unit"]].map(UNIT_PER_YEAR).fillna(1), S.val)
    out = pd.concat([L[["hhid", "val", "sold"]], S[["hhid", "val", "sold"]]])
    agg = out.groupby("hhid").agg(Q=("val", lambda v: v.sum(min_count=1)), sold=("sold", "sum")).reset_index()
    ql = L.groupby("hhid").q_large.sum(min_count=1).rename("Q_large").reset_index()
    agg = agg.merge(ql, on="hhid", how="left")
    agg["mkt_share"] = (agg.sold / agg.Q).clip(upper=1)
    return agg.drop(columns="sold")


def household(rnd):
    r = ROUNDS[rnd]
    pov = _read(rnd, "pov", ["hhid", "clust", "district", "ur", "member", "ae", "exp16_2", "cons1", "cons1_ae"])
    pov = pov.rename(columns={"exp16_2": "C_own", "cons1": "C", "cons1_ae": "C_ae"})
    pov["urban"] = pov.ur.eq(1).astype(float)
    p = persons(rnd)
    # composition
    a = p.age
    comp = p.assign(n_0_15=a.lt(16), n_1664=a.between(16, 64), n_65p=a.ge(65),
                    f1664=a.between(16, 64) & p.female.eq(1),
                    s1664=p.school.where(a.between(16, 64))).groupby("hhid").agg(
        n_members=("pid", "size"), n_0_15=("n_0_15", "sum"), n_1664=("n_1664", "sum"), n_65p=("n_65p", "sum"),
        f1664=("f1664", "sum"), adult_school=("s1664", "mean"), age_missing=("age", lambda v: v.isna().sum()))
    comp["share_female_1664"] = comp.f1664 / comp.n_1664.replace(0, np.nan)
    heads = p[p.is_head]
    nh = heads.groupby("hhid").size()
    heads = heads[heads.hhid.isin(nh[nh == 1].index)].set_index("hhid")
    hd = pd.DataFrame({"head_female": heads.female, "head_age": heads.age, "head_school": heads.school})
    hd["head_age2"] = hd.head_age ** 2 / 100
    hs = hd.head_school
    hd["head_edu_some_primary"] = hs.between(1, 5).astype(float).where(hs.notna())
    hd["head_edu_primary"] = hs.eq(6).astype(float).where(hs.notna())
    hd["head_edu_post_primary"] = hs.ge(7).astype(float).where(hs.notna())
    # labour
    j = jobs(rnd)
    lab = j.assign(Lfam=j.months.where(j.own, 0), Hfam=j.hours.where(j.own, 0),
                   Loff=j.months.where(j.off, 0), off=j.off).groupby("hhid").agg(
        Lfam=("Lfam", lambda v: v.sum(min_count=1)), Hfam=("Hfam", lambda v: v.sum(min_count=1)),
        Loff=("Loff", "sum"), any_off=("off", "max"), any_nonfarm=("nonfarm", "max"))
    # Hfam missing if any own-farm job worked last week has missing hours
    bad = j[j.own & j.hours.isna()].hhid.unique()
    lab.loc[lab.index.isin(bad), "Hfam"] = np.nan
    lab["any_off"] = lab.any_off.astype(float)
    lab["any_nonfarm"] = lab.any_nonfarm.astype(float)
    # land and hired labour
    pc = _read(rnd, "parcels", ["hhid", "s7cq4", r["cultivated"]])
    land = pc[pc[r["cultivated"]].eq(1)].groupby("hhid").s7cq4.sum().rename("Land")
    g = _read(rnd, "agexp", ["hhid", "s7gqcode", "s7gq2"])
    hired = g[g.s7gqcode.isin(HIRED_CODES)].assign(v=_num(g.s7gq2)).groupby("hhid").v.sum().rename("Hired")
    inputs = g[~g.s7gqcode.isin(HIRED_CODES)].assign(v=_num(g.s7gq2)).groupby("hhid").v.sum().rename("Inputs")
    q = crops(rnd, pov[["hhid", "district"]])
    d = (pov.merge(comp.reset_index(), on="hhid", how="left").merge(hd.reset_index(), on="hhid", how="left")
         .merge(lab.reset_index(), on="hhid", how="left").merge(land.reset_index(), on="hhid", how="left")
         .merge(hired.reset_index(), on="hhid", how="left").merge(inputs.reset_index(), on="hhid", how="left")
         .merge(q, on="hhid", how="left"))
    for c in ["Lfam", "Loff", "any_off", "any_nonfarm", "Hired", "Inputs"]:
        d[c] = d[c].fillna(0)
    d["round"] = rnd
    return d, person_work(p, j)


def person_work(p, j):
    """Person-level work profile: off-farm and own-farm jobs, months, hours last 7 days, main activity."""
    j = j.assign(off_m=j.months.where(j.off, 0), own_m=j.months.where(j.own, 0), off_h=j.hours.where(j.off, 0),
                 off_main=j.off & j.main, off_w7=j.off & j.worked7)
    w = j.groupby(["hhid", "pid"]).agg(
        off=("off", "max"), nonfarm=("nonfarm", "max"), own=("own", "max"), off_main=("off_main", "max"),
        off_w7=("off_w7", "max"), off_months=("off_m", "sum"), own_months=("own_m", "sum"),
        off_hours7=("off_h", lambda v: v.sum(min_count=len(v)))).reset_index()
    pp = p[["hhid", "pid", "age", "female", "school", "absent_work"]].merge(w, on=["hhid", "pid"], how="left")
    for c in ["off", "nonfarm", "own", "off_main", "off_w7"]:
        pp[c] = pp[c].fillna(False).astype(float)
    for c in ["off_months", "own_months"]:
        pp[c] = pp[c].fillna(0).clip(upper=12)
    return pp


def section_build():
    out, outp = [], []
    for rnd in ROUNDS:
        d, pp = household(rnd)
        n0 = len(d)
        d = d[~d.district.isin(KIGALI)]
        n1 = len(d)
        d = d[(d.Land > 0) & (d.Q > 0)]
        log(f"{rnd}: {n0:,} households; outside Kigali {n1:,}; cultivating with positive harvest value {len(d):,}; "
            f"no non-farm job {int((d.any_nonfarm == 0).sum()):,}; no off-farm job {int((d.any_off == 0).sum()):,}; of which <25% marketed "
            f"{int(((d.any_off == 0) & (d.mkt_share < .25)).sum()):,}; 0 members 16-64: {int((d.n_1664 == 0).sum())}; "
            f"no unique head: {int(d.head_age.isna().sum())}")
        out.append(d)
        pp = pp[pp.hhid.isin(d.hhid) & pp.age.between(16, 64)].assign(round=rnd)
        outp.append(pp)
    d = pd.concat(out, ignore_index=True)
    d["clust_id"] = d["round"] + "_" + d.clust.astype(int).astype(str)
    EXTRACT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(EXTRACT, index=False)
    log(f"-> {EXTRACT} ({len(d):,} rows)")
    pp = pd.concat(outp, ignore_index=True)
    pp.to_parquet(EXTRACT_P, index=False)
    log(f"-> {EXTRACT_P} ({len(pp):,} persons aged 16-64 in universe households)")


# ---------------------------------------------------------------------------------------------------------------- reg
def _logs(d):
    d = d.copy()
    with np.errstate(divide="ignore"):
        for c in ["n_1664", "Land", "Lfam", "Hfam", "Q", "Q_large", "C_own", "C", "C_ae"]:
            d[f"ln_{c}"] = np.log(d[c].where(d[c] > 0))
    d["ln_hired"] = np.log1p(d.Hired)
    d["ln_inputs"] = np.log1p(d.Inputs)
    d["ln1_Loff"] = np.log1p(d.Loff)
    d["off100"] = 100 * d.any_off
    d["ln_N"] = d.ln_n_1664
    return d


def samples(d):
    return {"FARM": d, "AGONLY": d[d.any_nonfarm == 0], "SUBS": d[d.any_off == 0],
            "SUBS25": d[(d.any_off == 0) & (d.mkt_share < 0.25)]}


def record(table, rnd, sample, outcome, est, n, G, extra=None):
    for t, r in est.iterrows():
        ROWS.append({"table": table, "round": rnd, "sample": sample, "outcome": outcome, "term": t, "coef": r.coef,
                     "se": r.se, "p_wcb": r.p_wcb, "obs": n, "clusters": G, **(extra or {})})


def _base(d, y, xs):
    return d.dropna(subset=[y] + xs + ["district"]).copy()


def ols(d, y, xs, test):
    d = _base(d, y, xs)
    xs = [x for x in xs if d[x].std() > 0]
    est, n, G = fe_ols(d, y, xs, ["district"], "clust_id", B=B_DRAWS, test=[t for t in test if t in xs])
    return est, n, G, d


def iv(d, y, endog, instr, exog, fe=("district",)):
    """Just-identified 2SLS with the fixed effects in `fe` partialled out (default district); CR1 cluster-robust SEs
    (normal p-values)."""
    fe = list(fe)
    d = _base(d, y, [endog, instr] + exog + fe)
    exog = [x for x in exog if d[x].std() > 0]
    D = fe_matrix(d, fe); kD = np.linalg.matrix_rank(D)
    Y = _resid(d[[y]].values.astype(float), D)[:, 0]
    X = _resid(d[[endog] + exog].values.astype(float), D)
    Z = _resid(d[[instr] + exog].values.astype(float), D)
    ZXi = np.linalg.inv(Z.T @ X)
    b = ZXi @ (Z.T @ Y); u = Y - X @ b
    g = d.clust_id.values; G = np.unique(g); n, k = X.shape
    meat = np.zeros((k, k))
    for c in G:
        s = Z[g == c].T @ u[g == c]; meat += np.outer(s, s)
    adj = len(G) / (len(G) - 1) * (n - 1) / (n - k - kD)
    se = np.sqrt(np.diag(adj * ZXi @ meat @ ZXi.T))
    from scipy.stats import norm
    p = 2 * norm.sf(np.abs(b / se))
    p[2:] = np.nan                                     # p-values for the focal terms only (ln Lfam, ln Land)
    est = pd.DataFrame({"coef": b, "se": se, "t": b / se, "p_wcb": p}, index=[endog] + exog)
    fs, _, _ = fe_ols(d, endog, [instr] + exog, fe, "clust_id", B=0, test=[])
    return est, n, len(G), d, fs.loc[instr]


T1_Y = ["ln_Lfam", "ln_Hfam", "ln_Q", "ln_Q_large", "ln_C_own", "ln_C", "ln_C_ae"]
LEVEL = {"ln_Lfam": "Lfam", "ln_Hfam": "Hfam", "ln_Q": "Q", "ln_Q_large": "Q_large", "ln_C_own": "C_own", "ln_C": "C",
         "ln_C_ae": "C_ae", "off100": "off100", "ln1_Loff": "Loff"}


def section_reg():
    d = _logs(pd.read_parquet(EXTRACT))
    pp = pd.read_parquet(EXTRACT_P)
    rhs = ["ln_N", "ln_Land"] + Z_COLS
    for rnd in ROUNDS:
        S = samples(d[d["round"] == rnd])
        # T1 reduced forms, SUBS
        for y in T1_Y:
            est, n, G, dd = ols(S["SUBS"], y, rhs, ["ln_N", "ln_Land"])
            record("T1", rnd, "SUBS", y, est, n, G, {"mean_level": dd[LEVEL[y]].mean()})
            log(f"T1 {rnd} {y}: b={est.coef['ln_N']:.3f} ({est.se['ln_N']:.3f}) n={n}")
        # T2 production function, SUBS
        sub = S["SUBS"]
        for spec, extra in [("OLS", []), ("OLS_h", ["ln_hired"])]:
            est, n, G, dd = ols(sub, "ln_Q", ["ln_Lfam", "ln_Land"] + Z_COLS + extra, ["ln_Lfam", "ln_Land"])
            record("T2", rnd, "SUBS", spec, est, n, G, {"QL_med": (dd.Q / dd.Lfam).median()})
        for spec, extra in [("IV", []), ("IV_h", ["ln_hired"])]:
            est, n, G, dd, fs = iv(sub, "ln_Q", "ln_Lfam", "ln_N", ["ln_Land"] + Z_COLS + extra)
            record("T2", rnd, "SUBS", spec, est, n, G, {"QL_med": (dd.Q / dd.Lfam).median(), "fs_coef": fs.coef,
                                                         "fs_se": fs.se, "fs_F": fs.t ** 2})
            log(f"T2 {rnd} {spec}: aL={est.coef['ln_Lfam']:.3f} ({est.se['ln_Lfam']:.3f}) FS F={fs.t**2:.0f}")
        # T3 samples
        for s in ("FARM", "AGONLY", "SUBS", "SUBS25"):
            for y in ["ln_Lfam", "ln_Q", "ln_C_own", "ln_C_ae"]:
                est, n, G, dd = ols(S[s], y, rhs, ["ln_N", "ln_Land"])
                record("T3", rnd, s, y, est.loc[["ln_N", "ln_Land"]], n, G)
        # T4 off-farm, FARM
        for y in ["off100", "ln1_Loff"]:
            est, n, G, dd = ols(S["FARM"], y, rhs, ["ln_N", "ln_Land"])
            record("T4", rnd, "FARM", y, est, n, G, {"mean_level": dd[LEVEL[y]].mean()})
        # T5 part-time profile of off-farm workers (persons 16-64 in FARM households)
        pr = pp[(pp["round"] == rnd) & (pp.off == 1)]
        for grp, x in [("ALL", pr), ("WAGEFARM", pr[pr.nonfarm == 0]), ("NONFARM", pr[pr.nonfarm == 1])]:
            w7 = x[x.off_w7 == 1].off_hours7.dropna()
            stats = {"persons": len(x), "also_own": 100 * x.own.mean(), "off_main": 100 * x.off_main.mean(),
                     "off_months": x.off_months.mean(), "off_lt6": 100 * x.off_months.lt(6).mean(),
                     "off_12": 100 * x.off_months.eq(12).mean(), "w7_share": 100 * x.off_w7.mean(),
                     "hours_med": w7.median(), "hours_lt35": 100 * w7.lt(35).mean(), "hours_n": len(w7),
                     "own_months": x[x.own == 1].own_months.mean(), "young": 100 * x.age.lt(30).mean(),
                     "absent_work": 100 * x.absent_work.mean()}
            for k, v in stats.items():
                ROWS.append({"table": "T5", "round": rnd, "sample": grp, "outcome": k, "term": "stat", "coef": v})
        # T6 production function with off-farm controls, FARM and AGONLY (2SLS)
        offc = ["ln1_Loff", "ln_inputs", "ln_hired"]
        for s in ("FARM", "AGONLY"):
            for spec, extra in [("IV", []), ("IV_off", offc)]:
                est, n, G, dd, fs = iv(S[s], "ln_Q", "ln_Lfam", "ln_N", ["ln_Land"] + Z_COLS + extra)
                record("T6", rnd, s, spec, est, n, G, {"QL_med": (dd.Q / dd.Lfam).median(), "fs_coef": fs.coef,
                                                       "fs_se": fs.se, "fs_F": fs.t ** 2})
                log(f"T6 {rnd} {s} {spec}: aL={est.coef['ln_Lfam']:.3f} ({est.se['ln_Lfam']:.3f}) F={fs.t**2:.0f}")
            est, n, G, dd = ols(S[s], "ln_Q", rhs + offc, ["ln_N", "ln_Land"])
            record("T6", rnd, s, "RF_off", est, n, G)
        # T7 who leaves: persons 16-64 in FARM households
        hh = S["FARM"][["hhid", "district", "clust_id", "ln_N", "ln_Land"] + Z_COLS]
        x = pp[pp["round"] == rnd].merge(hh, on="hhid", how="inner")
        x["young"] = x.age.lt(30).astype(float)
        x["young_x_lnN"] = x.young * x.ln_N
        x["off100"] = 100 * x.off
        x["absent100"] = 100 * x.absent_work
        prs = ["ln_N", "young", "young_x_lnN", "ln_Land", "female", "school"] + Z_COLS
        for y in ["off100", "absent100"]:
            est, n, G, dd = ols(x, y, prs, ["ln_N", "young", "young_x_lnN"])
            record("T7", rnd, "FARM", y, est, n, G, {"mean_level": dd[y].mean(),
                                                      "mean_young": dd[dd.young == 1][y].mean(),
                                                      "mean_old": dd[dd.young == 0][y].mean()})
            log(f"T7 {rnd} {y}: lnN={est.coef['ln_N']:.2f} young x lnN={est.coef['young_x_lnN']:.2f} n={n}")
        # T0 descriptives
        for s, x in S.items():
            for v in ["n_members", "n_1664", "n_0_15", "n_65p", "head_female", "head_age", "head_school",
                      "adult_school", "Land", "Lfam", "Hfam", "Q", "Q_large", "mkt_share", "Hired", "C_own", "C",
                      "C_ae", "any_off", "any_nonfarm", "urban"]:
                ROWS.append({"table": "T0", "round": rnd, "sample": s, "outcome": v, "term": "mean",
                             "coef": x[v].mean(), "se": x[v].std(), "obs": int(x[v].notna().sum()),
                             "clusters": x.clust_id.nunique()})
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


# ---------------------------------------------------------------------------------------------------------------- tex
def _st(p):
    return "" if pd.isna(p) else "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def _get(res, table, rnd, sample, outcome, term=None):
    q = res[(res.table == table) & (res["round"] == rnd) & (res["sample"] == sample) & (res.outcome == outcome)]
    if term is not None:
        q = q[q.term == term]
    return q.iloc[0] if len(q) else None


def _cells(r, d=3, pval=True):
    if r is None:
        return ["", "", ""]
    p = "" if pd.isna(r.p_wcb) or not pval else f"[{r.p_wcb:.3f}]"
    return [f"{r.coef:.{d}f}{_st(r.p_wcb)}", f"({r.se:.{d}f})", p]


def _rows(res, table, cols, terms, labels, d=3, pval=True):
    lines = []
    for t, lab in zip(terms, labels):
        cs = [_cells(_get(res, table, rn, s, o, t), d, pval) for rn, s, o in cols]
        if all(c[0] == "" for c in cs):
            continue
        for i in range(3 if pval else 2):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    return lines


def _foot(res, table, cols, items):
    return [f"{name} & " + " & ".join(f(_get(res, table, rn, s, o)) for rn, s, o in cols) + r" \\"
            for name, f in items]


def _wrap(caption, eq, ncol, head, body, notes, size=r"\scriptsize"):
    return ([rf"\begin{{table}}[p]\centering{size}\setlength{{\tabcolsep}}{{4pt}}", rf"\caption{{{caption}}}",
             r"\begin{threeparttable}",
             rf"\begin{{tabular}}{{l{'c' * ncol}}}", r"\toprule",
             rf"\multicolumn{{{ncol + 1}}}{{c}}{{{eq}}} \\", r"\midrule"] + head + [r"\midrule"] + body +
            [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize", rf"\item \textit{{Notes:}} {notes}",
             r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}", r"\clearpage"])


COMMON = (r"Households outside Kigali City that cultivated land in the last 12 months and report a positive harvest "
          r"value. OLS, unweighted, district fixed effects. Standard errors clustered by EICV sampling cluster (village) "
          r"in parentheses; wild cluster restricted bootstrap p-values (Webb weights, 999 draws) in brackets for the "
          r"focal terms; stars use those p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")
SUBSNOTE = (r"Sample SUBS: no household member has an off-farm job (wage farm, wage non-farm, own non-farm business, "
            r"non-farm unpaid or cooperative work), so all household work is on its own farm. ")
DEFS = (r"$N^{16\text{--}64}_h$: members aged 16--64. $\text{Land}_h$: area cultivated in the last 12 months (ares). "
        r"$L^{fam}_h$: person-months on the household's own farm (all members, last 12 months). $H^{fam}_h$: hours on "
        r"own farm in the last 7 days (households with positive hours). $Q_h$: reported value of the entire crop "
        r"harvest (RWF/yr). $Q^{large}_h$: kg of large crops (cereals, pulses, tubers, coffee) at the district median "
        r"sale price. $C^{own}_h$: own food consumption; $C_h$: total consumption; $C^{ae}_h$: consumption per adult "
        r"equivalent (NISR aggregates, RWF/yr). ")
ZNOTE = r"Head education omitted category: no schooling. "
YLAB = {"ln_Lfam": r"$\ln L^{fam}$", "ln_Hfam": r"$\ln H^{fam}$", "ln_Q": r"$\ln Q$", "ln_Q_large": r"$\ln Q^{large}$",
        "ln_C_own": r"$\ln C^{own}$", "ln_C": r"$\ln C$", "ln_C_ae": r"$\ln C^{ae}$",
        "off100": r"Any off-farm (0/100)", "ln1_Loff": r"$\ln(1+L^{off})$"}
SAMPLES = ("FARM", "AGONLY", "SUBS", "SUBS25")
SAMPNOTE = (r"Samples. All farm: every farm household. Farm work only: no member has a non-farm job (members may work "
            r"for wages on other farms). Own farm only: no member has any job off the household's own farm. Own farm, "
            r"$<$25\% sold: own-farm-only households selling less than a quarter of their harvest value. ")
SLAB = {"FARM": "All farm", "AGONLY": "Farm work only", "SUBS": "Own farm only", "SUBS25": r"Own farm, $<$25\% sold"}


def _fmt(x, d=0):
    return "" if pd.isna(x) else f"{x:,.{d}f}"


def section_tex():
    res = pd.read_csv(RESULTS)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.5in,landscape]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb}", r"\renewcommand{\arraystretch}{0.9}",
           r"\begin{document}"]
    zs = Z_COLS
    zl = [ZLAB[z] for z in zs]

    # T0 descriptives
    cols = [(rn, s, None) for rn in ROUNDS for s in SAMPLES]
    T0V = [("n_members", "Household size", 2), ("n_1664", "Members 16--64", 2), ("n_0_15", "Members 0--15", 2),
           ("n_65p", "Members 65+", 2), ("head_female", "Head female (share)", 2), ("head_age", "Head age", 1),
           ("head_school", "Head schooling (yrs)", 1), ("adult_school", "Mean schooling 16--64 (yrs)", 1),
           ("urban", "Urban (share)", 2), ("Land", "Land cultivated (ares)", 1),
           ("Lfam", "Family farm labour (person-months)", 1), ("Hfam", "Family farm hours, last 7 days", 1),
           ("Q", "Harvest value $Q$ (RWF/yr)", 0), ("Q_large", "Large crops at median prices (RWF/yr)", 0),
           ("mkt_share", "Share of harvest value sold", 2), ("Hired", "Hired labour spending (RWF/yr)", 0),
           ("C_own", "Own food consumption (RWF/yr)", 0), ("C", "Total consumption (RWF/yr)", 0),
           ("C_ae", "Consumption per adult equivalent (RWF/yr)", 0), ("any_off", "Any member off-farm (share)", 2),
           ("any_nonfarm", "Any member in non-farm work (share)", 2)]
    body = []
    for v, lab, dd in T0V:
        body.append(f"{lab} & " + " & ".join(_fmt(_get(res, "T0", rn, s, v).coef, dd) for rn, s, _ in cols) + r" \\")
    body += [r"\midrule", "Households & " + " & ".join(_fmt(_get(res, "T0", rn, s, "Q").obs) for rn, s, _ in cols)
             + r" \\", "Clusters & " + " & ".join(_fmt(_get(res, "T0", rn, s, "Q").clusters) for rn, s, _ in cols)
             + r" \\"]
    head = [r" & \multicolumn{4}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{4}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(SLAB[s] for _, s, _ in cols) + r" \\"]
    out += _wrap("Farm Households: Means by Sample (T0)", r"Unweighted means", 8, head, body,
                 r"Households outside Kigali City that cultivated land and report a positive harvest value. " +
                 SAMPNOTE + r"Hours: households with non-missing hours, including zeros. " + DEFS, size=r"\scriptsize")

    # T1, one table per round, all coefficients
    for rn in ROUNDS:
        cols = [(rn, "SUBS", y) for y in T1_Y]
        head = [r" & Labour input & & \multicolumn{2}{c}{Output} & \multicolumn{3}{c}{Consumption} \\",
                r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-8}",
                " & " + " & ".join(YLAB[y] for y in T1_Y) + r" \\",
                " & " + " & ".join(f"({i})" for i in range(1, 8)) + r" \\"]
        body = _rows(res, "T1", cols, ["ln_N", "ln_Land"], [r"$\ln N^{16\text{--}64}_h$", r"$\ln \text{Land}_h$"])
        body += _rows(res, "T1", cols, zs, zl, pval=False)
        body += [r"\midrule"] + _foot(res, "T1", cols, [
            ("Mean of $Y$ in levels", lambda r: _fmt(r.mean_level, 1 if r.mean_level < 1000 else 0)),
            ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
        out += _wrap(f"Household Size, Farm Labour, Output and Consumption on Subsistence Farms, "
                     f"{ROUNDS[rn]['label']} (T1)",
                     r"$Y_h=\alpha_{d(h)}+\beta\ln N^{16\text{--}64}_h+\lambda\ln\text{Land}_h+Z_h'\gamma+\varepsilon_h$",
                     7, head, body,
                     COMMON + SUBSNOTE + DEFS + r"Surplus labour (farm MPL $=0$) predicts $\beta>0$ in (1)--(2), "
                     r"$\beta=0$ in (3)--(4), and $\beta<0$ in (7). Column (2) drops households with zero hours "
                     r"in the interview week. " + ZNOTE, size=r"\scriptsize")

    # T2 production function, both rounds
    cols = [(rn, "SUBS", s) for rn in ROUNDS for s in ("OLS", "OLS_h", "IV", "IV_h")]
    head = [r" & \multicolumn{4}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{4}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            r" & OLS & OLS & 2SLS & 2SLS & OLS & OLS & 2SLS & 2SLS \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = _rows(res, "T2", cols, ["ln_Lfam", "ln_Land"], [r"$\ln L^{fam}_h$", r"$\ln\text{Land}_h$"])
    body += _rows(res, "T2", cols, ["ln_hired"] + zs, [ZLAB["ln_hired"]] + zl, pval=False)
    body += [r"\midrule"] + _foot(res, "T2", cols, [
        (r"First stage: coef. on $\ln N^{16\text{--}64}_h$ (dep. var. $\ln L^{fam}_h$)",
         lambda r: "" if pd.isna(r.get("fs_coef")) else f"{r.fs_coef:.3f} ({r.fs_se:.3f})"),
        ("First-stage F", lambda r: "" if pd.isna(r.get("fs_F")) else f"{r.fs_F:.0f}"),
        (r"Median $Q/L^{fam}$ (RWF per person-month)", lambda r: _fmt(r.QL_med)),
        (r"Implied MPL $=\hat\alpha_L\times$ median $Q/L^{fam}$", lambda r: _fmt(r.coef * r.QL_med)),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Crop Production Function on Subsistence Farms (T2)",
                 r"$\ln Q_h=\alpha_{d(h)}+\alpha_L\ln L^{fam}_h+\lambda\ln\text{Land}_h+Z_h'\gamma"
                 r"\,[+\kappa\ln(1+\text{Hired}_h)]+\varepsilon_h$",
                 8, head, body,
                 COMMON + SUBSNOTE + DEFS + r"2SLS: $\ln L^{fam}_h$ instrumented by $\ln N^{16\text{--}64}_h$ (just "
                 r"identified); 2SLS p-values in brackets are conventional cluster-robust (normal), not bootstrap. "
                 r"Hired: spending on hired farm labour (wages and terracing wages). Surplus labour predicts "
                 r"$\alpha_L=0$. The implied MPL is the output elasticity times median output per family "
                 r"person-month, in RWF per person-month. " + ZNOTE, size=r"\scriptsize")

    # T3 samples, focal only
    cols = [(rn, s, None) for rn in ROUNDS for s in SAMPLES]
    head = [r" & \multicolumn{4}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{4}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(SLAB[s] for _, s, _ in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = []
    for k, y in enumerate(["ln_Lfam", "ln_Q", "ln_C_own", "ln_C_ae"]):
        cy = [(rn, s, y) for rn, s, _ in cols]
        body += ([r"\midrule"] if k else []) + [rf"\multicolumn{{9}}{{l}}{{\textit{{Panel {'ABCD'[k]}. Outcome "
                                                 rf"{YLAB[y]}}}}} \\"]
        body += _rows(res, "T3", cy, ["ln_N", "ln_Land"], [r"$\ln N^{16\text{--}64}_h$", r"$\ln\text{Land}_h$"])
        body += _foot(res, "T3", cy, [("Households", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Household Size Elasticities by Sample (T3)",
                 r"$Y_h=\alpha_{d(h)}+\beta\ln N^{16\text{--}64}_h+\lambda\ln\text{Land}_h+Z_h'\gamma+\varepsilon_h$",
                 8, head, body,
                 COMMON + DEFS + r"$Z_h$ as in Table T1 (all coefficients in the CSV). " + SAMPNOTE)

    # T4 off-farm work, FARM, all coefficients
    cols = [(rn, "FARM", y) for rn in ROUNDS for y in ("off100", "ln1_Loff")]
    head = [r" & \multicolumn{2}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{2}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            " & " + " & ".join(YLAB[y] for _, _, y in cols) + r" \\", r" & (1) & (2) & (3) & (4) \\"]
    body = _rows(res, "T4", cols, ["ln_N", "ln_Land"], [r"$\ln N^{16\text{--}64}_h$", r"$\ln\text{Land}_h$"])
    body += _rows(res, "T4", cols, zs, zl, pval=False)
    body += [r"\midrule"] + _foot(res, "T4", cols, [
        ("Mean of $Y$ in levels", lambda r: _fmt(r.mean_level, 1)),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Household Size and Off-Farm Work, All Farm Households (T4)",
                 r"$Y_h=\alpha_{d(h)}+\beta\ln N^{16\text{--}64}_h+\lambda\ln\text{Land}_h+Z_h'\gamma+\varepsilon_h$",
                 4, head, body,
                 COMMON + r"Sample: all farm households. Any off-farm: 100 if any member has an off-farm job. "
                 r"$L^{off}_h$: person-months in off-farm jobs, all members. " + ZNOTE)
    # T5 part-time profile
    cols = [(rn, g) for rn in ROUNDS for g in ("ALL", "WAGEFARM", "NONFARM")]
    glab = {"ALL": "All off-farm", "WAGEFARM": "Farm wage only", "NONFARM": "Any non-farm"}
    T5V = [("persons", "Persons with an off-farm job", 0), ("also_own", r"Also work on own farm (\%)", 1),
           ("own_months", "Own-farm months, if any", 1),
           ("off_main", r"Off-farm job is main activity, last 12 months (\%)", 1),
           ("off_months", "Off-farm months, last 12 months", 1), ("off_12", r"Off-farm all 12 months (\%)", 1),
           ("off_lt6", r"Off-farm fewer than 6 months (\%)", 1), ("w7_share", r"Worked off-farm, last 7 days (\%)", 1),
           ("hours_med", "Off-farm hours, last 7 days: median", 0), ("hours_lt35", r"Off-farm hours $<$35 (\%)", 1),
           ("hours_n", "Persons with off-farm hours last 7 days", 0), ("young", r"Aged 16--29 (\%)", 1),
           ("absent_work", r"Away $\geq$1 month for work, last 12 months (\%)", 1)]
    t5 = lambda rn, g, v: res[(res.table == "T5") & (res["round"] == rn) & (res["sample"] == g) &
                              (res.outcome == v)].coef.iloc[0]
    body = [f"{lab} & " + " & ".join(_fmt(t5(rn, g, v), dd) for rn, g in cols) + r" \\" for v, lab, dd in T5V]
    head = [r" & \multicolumn{3}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{3}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
            " & " + " & ".join(glab[g] for _, g in cols) + r" \\"]
    out += _wrap("How Much Off-Farm Work Is Part-Time? Persons Aged 16--64 in Farm Households (T5)",
                 r"Unweighted means and shares", 6, head, body,
                 r"Persons aged 16--64 in farm households (all-farm sample) with at least one off-farm job in the "
                 r"last 12 months. Off-farm job: wage farm, wage non-farm, independent non-farm, non-farm unpaid or "
                 r"non-farm cooperative. Farm wage only: off-farm work is all farm wage work; any non-farm: at least "
                 r"one non-farm job. Main activity: the off-farm job is the job the person spent most time in over the "
                 r"last 12 months. Months are summed over a person's off-farm jobs and capped at 12. Hours: sum over "
                 r"off-farm jobs in the last 7 days, among persons who worked off-farm that week. Away for work: absent "
                 r"from the household in the last 12 months for seasonal work or working away (still a listed member).")

    # T6 production function with off-farm controls
    cols = [(rn, s_, sp) for rn in ROUNDS for s_ in ("FARM", "AGONLY") for sp in ("IV", "IV_off")]
    head = [r" & \multicolumn{4}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{4}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(SLAB[s_] for _, s_, _ in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = _rows(res, "T6", cols, ["ln_Lfam", "ln_Land"], [r"$\ln L^{fam}_h$", r"$\ln\text{Land}_h$"])
    body += _rows(res, "T6", cols, ["ln1_Loff", "ln_inputs", "ln_hired"] + zs,
                  [r"$\ln(1+L^{off}_h)$", r"$\ln(1+\text{Purchased inputs}_h)$", ZLAB["ln_hired"]] + zl, pval=False)
    body += [r"\midrule"] + _foot(res, "T6", cols, [
        (r"First stage: coef. on $\ln N^{16\text{--}64}_h$",
         lambda r: f"{r.fs_coef:.3f} ({r.fs_se:.3f})"), ("First-stage F", lambda r: f"{r.fs_F:.0f}"),
        (r"Implied MPL (RWF per person-month)", lambda r: _fmt(r.coef * r.QL_med)),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Production Function with Controls for Off-Farm Work, 2SLS (T6)",
                 r"$\ln Q_h=\alpha_{d(h)}+\alpha_L\ln L^{fam}_h+\lambda\ln\text{Land}_h+Z_h'\gamma"
                 r"\,[+\delta\ln(1+L^{off}_h)+\mu\ln(1+\text{Inputs}_h)+\kappa\ln(1+\text{Hired}_h)]+\varepsilon_h$",
                 8, head, body,
                 COMMON + DEFS + r"2SLS: $\ln L^{fam}_h$ instrumented by $\ln N^{16\text{--}64}_h$; conventional "
                 r"cluster-robust p-values. $L^{fam}_h$ counts own-farm months of every member, including members "
                 r"who also work off the farm. $L^{off}_h$: person-months in off-farm jobs. Purchased inputs: all "
                 r"agricultural expenditure other than hired labour (tools, seeds, fertiliser, pesticides, transport, "
                 r"storage, rental, other). Even columns add these controls; they absorb the channel by which off-farm "
                 r"work and its earnings could raise output (cash for inputs) or lower it (time off the farm). These "
                 r"are outcomes of household size and are used as a robustness check only. " + SAMPNOTE + ZNOTE)

    # T7 who leaves, person level
    cols = [(rn, "FARM", y) for rn in ROUNDS for y in ("off100", "absent100")]
    ylab = {"off100": r"Off-farm job (0/100)", "absent100": r"Away for work (0/100)"}
    head = [r" & \multicolumn{2}{c}{" + ROUNDS["EICV5"]["label"] + r"} & \multicolumn{2}{c}{" +
            ROUNDS["EICV4"]["label"] + r"} \\", r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            " & " + " & ".join(ylab[y] for _, _, y in cols) + r" \\", r" & (1) & (2) & (3) & (4) \\"]
    body = _rows(res, "T7", cols, ["ln_N", "young", "young_x_lnN"],
                 [r"$\ln N^{16\text{--}64}_h$", r"Aged 16--29 $y_i$", r"$y_i\times\ln N^{16\text{--}64}_h$"])
    body += _rows(res, "T7", cols, ["ln_Land", "female", "school"] + zs,
                  [r"$\ln\text{Land}_h$", "Female (own)", "Years of schooling (own)"] + zl, pval=False)
    body += [r"\midrule"] + _foot(res, "T7", cols, [
        ("Mean of $Y$, aged 16--29", lambda r: _fmt(r.mean_young, 1)),
        ("Mean of $Y$, aged 30--64", lambda r: _fmt(r.mean_old, 1)),
        ("Persons (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Who Works Off the Farm? Persons Aged 16--64 in Farm Households (T7)",
                 r"$Y_i=\alpha_{d(h)}+\beta\ln N^{16\text{--}64}_h+\phi y_i+\psi\,y_i\ln N^{16\text{--}64}_h"
                 r"+\lambda\ln\text{Land}_h+\theta_1\text{Female}_i+\theta_2\text{School}_i+Z_h'\gamma+\varepsilon_i$",
                 4, head, body,
                 COMMON.replace("Households outside", "Persons aged 16--64 in households outside") +
                 r"Sample: all farm households. Off-farm job: 100 if the person has any off-farm job in the last 12 "
                 r"months. Away for work: 100 if absent from the household at least one month in the last 12 for "
                 r"seasonal work or working away. Only current members are observed: people who left the household "
                 r"for good are not in the roster. $\beta$: effect for persons aged 30--64; $\beta+\psi$: for persons "
                 r"aged 16--29. " + ZNOTE)
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n")
    log(f"-> {TEX}")


SECTIONS = {"build": section_build, "reg": section_reg, "tex": section_tex}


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
