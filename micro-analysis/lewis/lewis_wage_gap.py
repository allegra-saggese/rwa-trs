"""
lewis_wage_gap.py -- farm MPL vs the farm wage vs the non-farm wage, in RWF per day and per hour (EICV5, EICV4).

Lewis (1954) needs three numbers in the same units:
  (A, weak form) the marginal product of family labour on the farm is below the wage paid for farm labour;
  (B) the modern (non-farm) wage exceeds the farm wage;
  (D) moving a worker from the farm to the modern sector gains (modern wage - farm MPL) per day.
This script puts them in RWF per day and per hour, using the same households as lewis_surplus_labour.py. Sector
differences only: no spatial design (district fixed effects are controls).

Data: EICV5 (2016/17; main) and EICV4 (2013/14), NISR cross-sections. Household extract from lewis_surplus_labour.py
(data/harmonized/extracts/eicv_lewis_households.parquet: harvest value Q, land, household size, samples, Z_h); raw
s6b/s6c job module (every job: status, industry, months, days and hours in the last 7 days, wage amount and unit);
person file (age, sex, schooling). Households outside Kigali City (districts 11-13).

1. Family labour in days and hours (own-farm jobs: status independent farmer / unpaid family farm worker)
   D_fam = sum over own-farm jobs of months x 4.33 x days per week;  H_fam = same with hours per week.
   Days (hours) per week: the job's days (hours) in the last 7 days if it was worked that week; otherwise the median
   among own-farm jobs worked that week in the same round (imputed: the week is seasonal and ~30% of own-farm jobs
   were not worked in the interview week).
2. Production function (2SLS; ln N1664 instruments the family labour measure; as T2 of lewis_surplus_labour.py):
   ln Q_h = a_d + a_X ln X_h + l ln Land_h + Z_h'g + e_h,  X in {D_fam, H_fam}, samples SUBS (own farm only) and FARM.
   Household MPL per day (hour) = a_X x Q_h / X_h. Baseline fixed effects: district and interview month (the
   household's interview month, s0; it absorbs the seasonality of days/hours per week, which come from the interview
   week while Q and months are 12-month recalls).
   W1C robustness (all farm households, days): (1) district FE only; (2) + interview month FE (baseline);
   (3) + crop-mix shares; (4)+ by main crop. Crop-mix share = share of harvest value Q in each crop group (banana,
   pulses, Irish potato, sweet potato, cassava, cereals, coffee; other omitted). Main crop = the group with the
   largest share. Crop choice responds to household labour (a "bad control"), so (3) and the main-crop samples are
   robustness checks, not the baseline.
3. Wages (wage jobs: status wage farm or wage non-farm; persons aged 16-64)
   Sector of the job by ISIC section: AG = A; IND = B-F (mining, manufacturing, utilities, construction);
   SERV = G-U (services not split further; includes domestic workers, ISIC T).
   Daily wage = net cash wage converted by its pay unit: day -> amount; week -> amount / days per week;
     month -> amount / (4.33 x days per week); year -> amount / (months worked x 4.33 x days per week).
     Days per week as in 1 (imputed by round x sector median when the job was not worked last week).
   Hourly wage = daily wage / (hours per week / days per week), jobs worked in the last 7 days only.
   Cash + in-kind: in-kind payments converted the same way and added (robustness).
   Daily wages trimmed at the 1st and 99th percentile within round (both tails).
4. Tables
   W1  production function in days and hours (2SLS), SUBS and FARM.
   W2  levels: medians and quartiles of APL, MPL, farm wage, IND wage, SERV wage, per day and per hour; ratios.
       Levels in constant 2017 RWF (Rwandan CPI); the coefficients CSV keeps nominal RWF.
   W2D why output per family farm day is lower in EICV5 (added 2026-12-05). Rounds pooled, constant 2017 RWF:
       Y_h = a + d EICV5_h + e_h, and with district + interview-month FE and Z_h, for each term of
       ln(Q/D) = ln Land + ln(Q/Land) - ln L - ln(D/4.33L) - ln 4.33, ln Land = ln parcels + ln(Land/parcels); the
       d's add up exactly on one sample. Price vs quantity: large crops (codes 1-12, same in both rounds) in kg at
       each round's district prices and at fixed EICV5 national prices.
   W2A the same split as ratios of means (households weighted by output, land, days), plus medians.
       Village test: share of households whose MPL per day is below the median farm daily wage in their own village
       (EICV cluster with >= 3 farm wage jobs).
   W3  wage gaps, job level: ln w_j = a + b_I IND_j + b_S SERV_j + X_i'k + e_j  (AG omitted)
       (1) daily, district FE; (2) + person controls; (3) household FE + person controls; (4) hourly + controls;
       (5) daily cash + in-kind + controls; (6) person FE (persons holding wage jobs in two sectors).
       X_i: female, age bands (16-19, 20-24, 30-39, 40-49, 50-64; 25-29 omitted), years of schooling, urban.
   OLS, unweighted; standard errors clustered by EICV cluster (village); wild cluster restricted bootstrap p-values
   (Webb, 999 draws) on the sector terms. Household and person FE are removed by within-demeaning; the FE are nested
   in clusters, so no degrees-of-freedom correction is made for them (as xtreg).

5. Added 2026-12-05 (Allegra): what drives sector differences in wage income, and is farm wage work rationed?
   Annual earnings of a wage job E_j = w_j x d_j x 4.33 x m_j (daily wage, days per week, months; 0 months -> 0.5).
   W4  E and each component on IND, SERV and X_i, district FE and household FE, in logs (ln E = ln w + ln d + ln m +
       ln 4.33, so the sector coefficients add up exactly) and in levels (E in '000 RWF). W4 levels table: component
       medians by sector and a Shapley split of the gap in 4.33 w d m (at the medians) into rate, days and months.
   W5  contract type (s6cq16: daily worker; temporary/casual/seasonal/other; permanent): shares and medians by sector;
       ln w, ln E and E on contract and sector dummies; daily workers only; household FE.
   W6  all-farm households with a member in agricultural wage work: the member's own wage vs the household's MPL (per
       day and hour), the member's wage days and own-farm days per year, and the income forgone on own-farm days.

Sections (python micro-analysis/lewis/lewis_wage_gap.py --list)
  build   wage-job and family-labour extracts -> data/harmonized/extracts/eicv_lewis_wagejobs.parquet,
          eicv_lewis_famdays.parquet
  cropmix interview month and crop-group value shares -> data/harmonized/extracts/eicv_lewis_cropmix.parquet
  reg     W1, W1C, W1T, W2, W3, W4, W5, W6 -> output/tables/regressions/lewis_wage_gap.csv
  landcrops parcels cultivated and large-crop kg at fixed EICV5 prices -> eicv_lewis_landcrops.parquet
  rounds  W2D, W2A -> output/tables/regressions/lewis_wage_gap_rounds.csv
  tex     micro-analysis/latex/lewis_wage_gap_tables.tex (AER layout; compile with pdflatex)
  slides  micro-analysis/latex/slide_tables/lewis_*.tex and .pdf: tables for the presentation, each a standalone document whose page
          is cropped to the table. Built from the results file and from the tex above, so nothing is re-estimated.
          lewis_w1_slide, lewis_w3_slide: EICV5 only, focal coefficients, controls reported as Yes/No.
          lewis_w1_full, lewis_w3_full, lewis_w4_full, lewis_w5_full: the complete tables, unchanged.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # repository root
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "helpers"))
sys.path.insert(0, str(ROOT / "micro-analysis"))
import paths as P  # noqa: E402
import aer_tex  # noqa: E402  (stars, coefficient cells, table environments)
from regression import fe_ols  # noqa: E402
import lewis_surplus_labour as S  # noqa: E402  (household extract, round dictionaries, readers, 2SLS)
import slide_tables  # noqa: E402  (standalone tables for the presentation)

JOBS_X = P.HARM_EXTRACTS / "eicv_lewis_wagejobs.parquet"
FAM_X = P.HARM_EXTRACTS / "eicv_lewis_famdays.parquet"
CROP_X = P.HARM_EXTRACTS / "eicv_lewis_cropmix.parquet"
RESULTS = P.TABLES_REG / "lewis_wage_gap.csv"
TEX = P.REPO_LATEX / "lewis_wage_gap_tables.tex"

WEEKS = 52 / 12                    # 4.33 weeks per month
CONTRACT = {1: "PERM", 2: "FIXED", 3: "FIXED", 4: "FIXED", 6: "FIXED", 5: "DAILY"}   # s6cq16
CONTRACT_LAB = {"DAILY": "Daily worker", "FIXED": "Temporary, casual or seasonal", "PERM": "Permanent"}
PDAYS_X = P.HARM_EXTRACTS / "eicv_lewis_persondays.parquet"
W4_LOG = ["ln_E", "ln_w_day", "ln_dpw", "ln_months"]
W4_LEV = ["E_k", "w_day", "dpw", "months_e"]
W4_LAB = {"ln_E": r"$\ln E_j$", "ln_w_day": r"$\ln w_j$", "ln_dpw": r"$\ln d_j$", "ln_months": r"$\ln m_j$",
          "E_k": r"$E_j$ ('000 RWF)", "w_day": r"$w_j$ (RWF)", "dpw": r"$d_j$ (days)", "months_e": r"$m_j$ (months)"}
B_DRAWS = 999
WAGE = {"EICV5": dict(days="s6bq09", amt="s6cq17a", unit="s6cq17b", ik="s6cq19a", iku="s6cq19b"),
        "EICV4": dict(days="s6bq11", amt="s6cq23a", unit="s6cq23b", ik="s6cq25a", iku="s6cq25b")}
SECTOR_LAB = {"AG": "Agriculture", "IND": "Industry and construction", "SERV": "Services"}
AGE_B = [("16-19", 16, 19), ("20-24", 20, 24), ("30-39", 30, 39), ("40-49", 40, 49), ("50-64", 50, 64)]
X_P = ["female"] + [f"age_{a}" for a, _, _ in AGE_B] + ["school", "urban"]
XLAB = {"female": "Female", **{f"age_{a}": f"Age {a}" for a, _, _ in AGE_B}, "school": "Years of schooling",
        "urban": "Urban"}
ROWS = []

# Interview month (household file s0) and crop groups for the crop-mix robustness (W1C).
HHFILE = {"EICV5": ("EICV5_CS_cs_s0_s5_household.dta", "s0q18m"), "EICV4": ("EICV4_CS_cs_s0_s5_household.dta", "s0q19m")}
CROP_LARGE = {1: "cereal", 2: "cereal", 3: "cereal", 4: "cereal", 5: "cereal", 13: "cereal", 6: "potato",
              7: "pulse", 8: "pulse", 9: "pulse", 10: "pulse", 12: "coffee", 15: "cassava"}
CROP_SMALL = {13: "cereal", 14: "cassava", 15: "cassava", 57: "cassava", 17: "sweetpot", 19: "banana", 20: "banana",
              21: "banana", 37: "pulse", 55: "pulse"}
CROP_G = ["banana", "pulse", "potato", "sweetpot", "cassava", "cereal", "coffee"]      # "other" omitted
CROP_LAB = {"banana": "Banana (cooking, beer, fruit)", "pulse": "Beans and other pulses", "potato": "Irish potato",
            "sweetpot": "Sweet potato", "cassava": "Cassava", "cereal": "Maize, sorghum and other cereals",
            "coffee": "Coffee", "other": "Other (vegetables, fruit, yam, oilseeds)"}
FE_M = ("district", "int_month")
# Constant 2017 RWF for the levels in Table W2, so the two rounds compare in real terms.
# Rwandan consumer price index, annual average (World Bank WDI FP.CPI.TOTL, 2010 = 100, retrieved 2026-12-05),
# dated by the year each survey's fieldwork ends. value_2017RWF = value_nominal x CPI_2017 / CPI_year.
# Base 2017 (EICV5, the main round) leaves EICV5 values unchanged, so they match the nominal RWF in W1 and W3-W6.
CPI_BASE = 2017
CPI = {2014: 123.236367612123, 2017: 146.629287289695}
CPI_YEAR = {"EICV4": 2014, "EICV5": 2017}
DEFL = {rn: CPI[y] / CPI[CPI_BASE] for rn, y in CPI_YEAR.items()}    # divide nominal by this: EICV4 0.840, EICV5 1
LANDC_X = P.HARM_EXTRACTS / "eicv_lewis_landcrops.parquet"
ROUNDS_CSV = P.TABLES_REG / "lewis_wage_gap_rounds.csv"
FIXED_CROPS = list(range(1, 13))   # large-crop codes with the same meaning in both rounds: rice ... coffee
# W2D outcomes. Identities (household level, exact): ln APL = ln Q - ln D; ln Q = ln Land + ln(Q/Land);
# ln Land = ln parcels + ln(mean parcel size); ln D = ln person-months + ln(days per week) + ln 4.33.
W2D_Y = [("r_lnAPL", r"$\ln(Q_h/D_h)$: output per family farm day", 0),
         ("r_lnQ", r"$\ln Q_h$: harvest value", 1),
         ("r_lnLand", r"$\ln\text{Land}_h$: area cultivated", 2),
         ("r_lnNP", r"$\ln P_h$: parcels cultivated", 3),
         ("r_lnPS", r"$\ln(\text{Land}_h/P_h)$: mean parcel size", 3),
         ("r_lnYield", r"$\ln(Q_h/\text{Land}_h)$: harvest value per are", 2),
         ("r_lnD", r"$\ln D_h$: family farm days", 1),
         ("r_lnPM", r"$\ln L_h$: family person-months", 2),
         ("r_lnDPW", r"$\ln(D_h/4.33L_h)$: days per week", 2)]
W2D_CHK = [("r_lnQ", r"$\ln Q_h$: harvest value (same households)"),
           ("r_lnQl", r"$\ln Q^{large}_h$: large crops, kg $\times$ own-round district price"),
           ("r_lnQf", r"$\ln Q^{fixed}_h$: large crops, kg $\times$ EICV5 national price")]


def log(msg):
    print(f"[lewis-wage] {msg}", flush=True)


def sector(isic):
    i = pd.to_numeric(isic, errors="coerce")
    return pd.Series(np.select([i.eq(1), i.between(2, 6), i.between(7, 21)], ["AG", "IND", "SERV"], ""),
                     index=isic.index)


def job_frame(rnd):
    r, w = S.ROUNDS[rnd], WAGE[rnd]
    cols = ["hhid", "pid", "s6bq15", "s6bq4b", r["months"], r["worked7"], r["hours"], w["days"], w["amt"], w["unit"],
            w["ik"], w["iku"], "s6cq16"] + (["s6cq22"] if rnd == "EICV4" else [])
    j = S._read(rnd, "jobs", cols)
    j["contract"] = j.s6cq16.map(CONTRACT)
    j["tax"] = j.s6cq22.eq(1).astype(float).where(j.s6cq22.isin([1, 2, 3])) if "s6cq22" in j else np.nan
    j["months"] = S._num(j[r["months"]]).clip(upper=12)
    j["w7"] = j[r["worked7"]].eq(1)
    j["days7"] = S._num(j[w["days"]]).where(j.w7 & S._num(j[w["days"]]).between(1, 7))
    j["hours7"] = S._num(j[r["hours"]]).where(j.w7 & S._num(j[r["hours"]]).between(1, 112))
    j["sector"] = sector(j.s6bq4b)
    j["own"] = j.s6bq15.isin(S.OWN_FARM)
    j["wage"] = j.s6bq15.isin([1, 2])
    return j


def _per_day(amount, unit, dpw, months):
    a = S._num(amount)
    return np.select([unit.eq(1), unit.eq(2), unit.eq(3), unit.eq(4)],
                     [a, a / dpw, a / (WEEKS * dpw), a / (months.clip(lower=1) * WEEKS * dpw)], np.nan)


def section_build():
    hh = pd.read_parquet(S.EXTRACT)
    fam_out, job_out, pdays = [], [], []
    for rnd in S.ROUNDS:
        j = job_frame(rnd)
        # family labour in days and hours (own-farm jobs)
        o = j[j.own].copy()
        md, mh = o.days7.median(), o.hours7.median()
        o["dpw"] = o.days7.fillna(md); o["hpw"] = o.hours7.fillna(mh)
        o["D"] = o.months * WEEKS * o.dpw; o["H"] = o.months * WEEKS * o.hpw
        f = o.groupby("hhid").agg(D_fam=("D", lambda v: v.sum(min_count=1)),
                                  H_fam=("H", lambda v: v.sum(min_count=1))).reset_index().assign(round=rnd)
        pdays.append(o.groupby(["hhid", "pid"]).agg(own_days=("D", "sum"), own_hours=("H", "sum"))
                     .reset_index().assign(round=rnd))
        log(f"{rnd}: own-farm jobs {len(o):,}; worked last 7 days {o.days7.notna().mean():.1%}; imputed days/week "
            f"{md:.0f}, hours/week {mh:.0f}")
        fam_out.append(f)
        # wage jobs
        p = S.persons(rnd)[["hhid", "pid", "age", "female", "school"]]
        wj = j[j.wage & j.sector.ne("")].merge(p, on=["hhid", "pid"], how="left")
        wj = wj.merge(hh[hh["round"] == rnd][["hhid"]].assign(farm_hh=1), on="hhid", how="left")
        meds = wj.groupby("sector").days7.median()
        wj["dpw"] = wj.days7.fillna(wj.sector.map(meds))
        wj["w_day"] = _per_day(wj[WAGE[rnd]["amt"]], wj[WAGE[rnd]["unit"]], wj.dpw, wj.months)
        ik = _per_day(wj[WAGE[rnd]["ik"]], wj[WAGE[rnd]["iku"]], wj.dpw, wj.months)
        wj["w_day_ik"] = wj.w_day + np.nan_to_num(ik)
        wj["w_hour"] = wj.w_day / (wj.hours7 / wj.days7)
        wj["round"] = rnd
        job_out.append(wj)
    fam = pd.concat(fam_out, ignore_index=True)
    jobs = pd.concat(job_out, ignore_index=True)
    # sample: households outside Kigali, persons 16-64, positive wage; trim daily wage 1/99 within round
    pov = pd.concat([S._read(r, "pov", ["hhid", "clust", "district", "ur"]).assign(round=r) for r in S.ROUNDS])
    jobs = jobs.merge(pov, on=["hhid", "round"], how="left")
    n0 = len(jobs)
    jobs = jobs[~jobs.district.isin(S.KIGALI) & jobs.age.between(16, 64) & (jobs.w_day > 0)]
    lo = jobs.groupby("round").w_day.transform(lambda v: v.quantile(.01))
    hi = jobs.groupby("round").w_day.transform(lambda v: v.quantile(.99))
    n1 = len(jobs)
    jobs = jobs[jobs.w_day.between(lo, hi)].copy()
    log(f"wage jobs {n0:,}; outside Kigali, 16-64, positive wage {n1:,}; after 1/99 trim {len(jobs):,}")
    jobs["urban"] = jobs.ur.eq(1).astype(float)
    jobs["clust_id"] = jobs["round"] + "_" + jobs.clust.astype(int).astype(str)
    # annual earnings of the job: daily wage x days per week x 4.33 x months (0 months -> 0.5: under a month)
    jobs["months_e"] = jobs.months.where(jobs.months > 0, 0.5)
    jobs["E"] = jobs.w_day * jobs.dpw * WEEKS * jobs.months_e
    keep = ["round", "hhid", "pid", "clust_id", "district", "urban", "farm_hh", "age", "female", "school", "sector",
            "s6bq15", "contract", "tax", "months", "months_e", "w7", "days7", "hours7", "dpw", "w_day", "w_day_ik",
            "w_hour", "E"]
    jobs[keep].to_parquet(JOBS_X, index=False)
    pd.concat(pdays, ignore_index=True).to_parquet(PDAYS_X, index=False)
    fam.to_parquet(FAM_X, index=False)
    log(f"-> {JOBS_X} ({len(jobs):,}), {FAM_X} ({len(fam):,})")


# ---------------------------------------------------------------------------------------------------------------- reg
def record(table, rnd, sample, outcome, est, n, G, extra=None):
    for t, r in est.iterrows():
        ROWS.append({"table": table, "round": rnd, "sample": sample, "outcome": outcome, "term": t, "coef": r.coef,
                     "se": r.se, "p_wcb": r.p_wcb, "obs": n, "clusters": G, **(extra or {})})


def stat(table, rnd, sample, outcome, v, n=np.nan, **kw):
    ROWS.append({"table": table, "round": rnd, "sample": sample, "outcome": outcome, "term": "stat", "coef": v,
                 "obs": n, **kw})


def shapley(base, target):
    """Shapley split of target_product - base_product (product of three factors x 4.33) into the contribution of
    each factor: the average, over the 6 orderings, of the change when that factor moves from base to target."""
    from itertools import permutations
    names = ["rate", "days", "months"]
    contrib = dict.fromkeys(names, 0.0)
    orders = list(permutations(range(3)))
    for o in orders:
        cur = np.array(base, dtype=float)
        for i in o:
            before = cur.prod() * WEEKS
            cur[i] = target[i]
            contrib[names[i]] += (cur.prod() * WEEKS - before) / len(orders)
    return contrib


def within(d, y, xs, g):
    """Demean y and xs within group g (one-way FE); drop singleton groups."""
    d = d.dropna(subset=[y] + xs).copy()
    d = d[d.groupby(g)[y].transform("size") > 1]
    for c in [y] + xs:
        d[c] = d[c] - d.groupby(g)[c].transform("mean")
    return d


def section_cropmix():
    out = []
    for rnd in S.ROUNDS:
        r = S.ROUNDS[rnd]
        f, mcol = HHFILE[rnd]
        m = S._read(rnd, "pov", ["hhid"])  # universe of hhids
        h, _ = S.pyreadstat.read_dta(str(S.EICV / r["dir"] / f), usecols=["hhid", mcol])
        h = h.rename(columns={mcol: "int_month"})
        L = S._read(rnd, "large", ["hhid", r["crop"], r["l_val"]])
        L = pd.DataFrame({"hhid": L.hhid, "g": S._num(L[r["crop"]]).map(CROP_LARGE).fillna("other"),
                          "val": S._num(L[r["l_val"]])})
        Sm = S._read(rnd, "small", ["hhid", "s7eq2", r["s_val"]])
        Sm = pd.DataFrame({"hhid": Sm.hhid, "g": S._num(Sm.s7eq2).map(CROP_SMALL).fillna("other"),
                           "val": S._num(Sm[r["s_val"]])})
        v = pd.concat([L, Sm]).dropna(subset=["val"]).pivot_table(index="hhid", columns="g", values="val",
                                                                   aggfunc="sum", fill_value=0)
        for g in CROP_G + ["other"]:
            if g not in v:
                v[g] = 0.0
        tot = v[CROP_G + ["other"]].sum(axis=1)
        sh = v[CROP_G + ["other"]].div(tot.where(tot > 0), axis=0)
        sh["main_crop"] = sh.idxmax(axis=1).where(tot > 0)
        sh["main_share"] = sh[CROP_G + ["other"]].max(axis=1)
        sh = sh.rename(columns={g: f"sh_{g}" for g in CROP_G + ["other"]}).reset_index()
        d = m.merge(h, on="hhid", how="left").merge(sh, on="hhid", how="left").assign(round=rnd)
        log(f"{rnd}: interview month missing {d.int_month.isna().sum()}; months "
            f"{sorted(d.int_month.dropna().astype(int).unique())}")
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d.to_parquet(CROP_X, index=False)
    log(f"-> {CROP_X} ({len(d):,})")


def iv_multi(d, y, endog, instr, exog, fe=FE_M):
    """Just-identified 2SLS with several endogenous regressors; fixed effects partialled out; CR1 cluster-robust
    variance. Returns estimates, full variance matrix, n, clusters, first-stage F per endogenous regressor (cluster-
    robust Wald test that the excluded instruments are jointly zero, divided by their number)."""
    fe = list(fe)
    d = d.dropna(subset=[y] + endog + instr + exog + fe).copy()
    D = S.fe_matrix(d, fe); kD = np.linalg.matrix_rank(D)
    Y = S._resid(d[[y]].values.astype(float), D)[:, 0]
    X = S._resid(d[endog + exog].values.astype(float), D)
    Z = S._resid(d[instr + exog].values.astype(float), D)
    g = d.clust_id.values; G = np.unique(g); n, k = X.shape
    adj = len(G) / (len(G) - 1) * (n - 1) / (n - k - kD)
    def sandwich(A, B, u):        # (A'B)^-1 (sum_g A_g'u_g u_g'A_g) (B'A)^-1
        Ai = np.linalg.inv(A.T @ B); meat = np.zeros((A.shape[1], A.shape[1]))
        for c in G:
            sg = A[g == c].T @ u[g == c]; meat += np.outer(sg, sg)
        return adj * Ai @ meat @ Ai.T
    b = np.linalg.solve(Z.T @ X, Z.T @ Y); u = Y - X @ b
    V = sandwich(Z, X, u)
    se = np.sqrt(np.diag(V))
    from scipy.stats import norm
    p = 2 * norm.sf(np.abs(b / se)); p[len(endog) + 2:] = np.nan
    names = endog + exog
    est = pd.DataFrame({"coef": b, "se": se, "t": b / se, "p_wcb": p}, index=names)
    Fs = {}
    m = len(instr)
    for e in endog:
        xe = S._resid(d[[e]].values.astype(float), D)[:, 0]
        pi = np.linalg.lstsq(Z, xe, rcond=None)[0]; v = xe - Z @ pi
        Vp = sandwich(Z, Z, v)[:m, :m]
        Fs[e] = float(pi[:m] @ np.linalg.solve(Vp, pi[:m]) / m)
    return est, pd.DataFrame(V, index=names, columns=names), n, len(G), d, Fs


TL_ENDOG = ["lnD_c", "lnD2", "lnDL"]
TL_INSTR = ["lnN_c", "lnN2", "lnNL"]


def translog_vars(d):
    """Centred logs (sample means), so the coefficient on lnD_c is the labour elasticity at the sample mean."""
    d = d.dropna(subset=["ln_D", "ln_N", "ln_Land"]).copy()
    for v, c in [("ln_D", "lnD_c"), ("ln_N", "lnN_c"), ("ln_Land", "lnL_c")]:
        d[c] = d[v] - d[v].mean()
    d["lnD2"] = 0.5 * d.lnD_c ** 2; d["lnN2"] = 0.5 * d.lnN_c ** 2; d["lnL2"] = 0.5 * d.lnL_c ** 2
    d["lnDL"] = d.lnD_c * d.lnL_c; d["lnNL"] = d.lnN_c * d.lnL_c
    return d


def section_reg():
    hh = (S._logs(pd.read_parquet(S.EXTRACT)).merge(pd.read_parquet(FAM_X), on=["hhid", "round"], how="left")
          .merge(pd.read_parquet(CROP_X), on=["hhid", "round"], how="left"))
    SH = [f"sh_{g}" for g in CROP_G]
    with np.errstate(divide="ignore"):
        hh["ln_D"] = np.log(hh.D_fam.where(hh.D_fam > 0))
        hh["ln_H"] = np.log(hh.H_fam.where(hh.H_fam > 0))
    jobs = pd.read_parquet(JOBS_X)
    pdays = pd.read_parquet(PDAYS_X)
    for a, lo, hi in AGE_B:
        jobs[f"age_{a}"] = jobs.age.between(lo, hi).astype(float)
    jobs["IND"] = jobs.sector.eq("IND").astype(float)
    jobs["SERV"] = jobs.sector.eq("SERV").astype(float)
    with np.errstate(divide="ignore"):
        for c in ["w_day", "w_day_ik", "w_hour", "E", "dpw"]:
            jobs[f"ln_{c}"] = np.log(jobs[c].where(jobs[c] > 0))
        jobs["ln_months"] = np.log(jobs.months_e)
    jobs["E_k"] = jobs.E / 1000
    for rnd in S.ROUNDS:
        samp = S.samples(hh[hh["round"] == rnd])
        J = jobs[jobs["round"] == rnd]
        # W1 production function in days / hours; household MPL
        mpl = {}
        for s in ("SUBS", "FARM"):
            for X, lev in [("ln_D", "D_fam"), ("ln_H", "H_fam")]:
                est, n, G, dd, fs = S.iv(samp[s], "ln_Q", X, "ln_N", ["ln_Land"] + S.Z_COLS, fe=FE_M)
                a = est.coef[X]
                record("W1", rnd, s, X, est, n, G, {"fs_coef": fs.coef, "fs_se": fs.se, "fs_F": fs.t ** 2})
                apl = dd.Q / dd[lev]
                mpl[(s, X)] = dd.assign(apl=apl, mpl=a * apl)[["hhid", "clust_id", "apl", "mpl"]]
                log(f"W1 {rnd} {s} {X}: a={a:.3f} ({est.se[X]:.3f}) n={n}; median MPL {np.median(a * apl):,.0f}")
        # W1T translog in days: e_h = b_D + b_DD lnD_c + b_DL lnL_c; MPL_h = e_h Q_h / D_h
        farm_wage = J[J.sector == "AG"].w_day.median()
        for s in ("SUBS", "FARM"):
            dt = translog_vars(samp[s])
            est, V, n, G, dd, Fs = iv_multi(dt, "ln_Q", TL_ENDOG, TL_INSTR, ["lnL_c", "lnL2"] + S.Z_COLS)
            b = est.coef
            dd["e"] = b["lnD_c"] + b["lnD2"] * dd.lnD_c + b["lnDL"] * dd.lnL_c
            dd["mpl"] = dd.e * dd.Q / dd.D_fam
            dd["dpa"] = dd.D_fam / dd.Land                         # family days per are
            # joint test b_DD = b_DL = 0 (Cobb-Douglas)
            r = b[["lnD2", "lnDL"]].values; Vr = V.loc[["lnD2", "lnDL"], ["lnD2", "lnDL"]].values
            from scipy.stats import chi2
            w = float(r @ np.linalg.solve(Vr, r))
            record("W1T", rnd, s, "ln_Q", est, n, G,
                   {"fs_F_lnD": Fs["lnD_c"], "fs_F_lnD2": Fs["lnD2"], "fs_F_lnDL": Fs["lnDL"], "cd_wald": w,
                    "cd_p": chi2.sf(w, 2), "e_med": dd.e.median(), "e_neg": 100 * (dd.e <= 0).mean(),
                    "mpl_med": dd.mpl.median(), "farm_wage": farm_wage})
            dd["qt"] = pd.qcut(dd.dpa, 5, labels=False) + 1
            for qn, x in dd.groupby("qt"):
                gr = np.array([1.0, x.lnD_c.median(), x.lnL_c.median()])
                Vg = V.loc[["lnD_c", "lnD2", "lnDL"], ["lnD_c", "lnD2", "lnDL"]].values
                e_at = float(gr @ b[["lnD_c", "lnD2", "lnDL"]].values)
                stat("W1T_Q", rnd, s, f"q{qn}", e_at, len(x), se=float(np.sqrt(gr @ Vg @ gr)),
                     dpa=x.dpa.median(), mpl=x.mpl.median(), ratio=x.mpl.median() / farm_wage,
                     below=100 * (x.mpl < farm_wage).mean(), e_neg=100 * (x.e <= 0).mean())
            log(f"W1T {rnd} {s}: bD={b['lnD_c']:.3f} bDD={b['lnD2']:.3f} bDL={b['lnDL']:.3f} CD p={chi2.sf(w, 2):.3f} "
                f"F={Fs} n={n}")
        # W1C robustness: all farm households, days. Fixed effects and crop mix; then by main crop.
        F = samp["FARM"]
        specs = [("FE_D", F, [], ("district",)), ("FE_DM", F, [], FE_M), ("CROPSH", F, SH, FE_M)]
        specs += [(f"MAIN_{g}", F[F.main_crop == g], [], FE_M) for g in CROP_G + ["other"]]
        for name, dsub, extra, fe in specs:
            if len(dsub) < 300:
                continue
            est, n, G, dd, fs = S.iv(dsub, "ln_Q", "ln_D", "ln_N", ["ln_Land"] + S.Z_COLS + extra, fe=fe)
            apl = dd.Q / dd.D_fam
            record("W1C", rnd, "FARM", name, est, n, G, {"fs_coef": fs.coef, "fs_se": fs.se, "fs_F": fs.t ** 2,
                                                          "mpl_med": np.median(est.coef["ln_D"] * apl),
                                                          "share_hh": len(dsub) / len(F)})
            log(f"W1C {rnd} {name}: a={est.coef['ln_D']:.3f} ({est.se['ln_D']:.3f}) n={n} F={fs.t ** 2:.0f}")
        # W2 levels
        q = lambda v: (v.quantile(.25), v.median(), v.quantile(.75), v.mean(), int(v.notna().sum()))
        for unit, X, wcol in [("day", "ln_D", "w_day"), ("hour", "ln_H", "w_hour")]:
            for s in ("SUBS", "FARM"):
                m = mpl[(s, X)]
                for nm, v in [("APL", m.apl), ("MPL", m.mpl)]:
                    p25, p50, p75, mu, n = q(v.dropna())
                    stat("W2", rnd, s, f"{nm}_{unit}", p50, n, p25=p25, p75=p75, mean=mu)
            for sec in ("AG", "IND", "SERV"):
                p25, p50, p75, mu, n = q(J[J.sector == sec][wcol].dropna())
                stat("W2", rnd, sec, f"wage_{unit}", p50, n, p25=p25, p75=p75, mean=mu)
                fh = J[(J.sector == sec) & (J.farm_hh == 1)][wcol].dropna()
                stat("W2", rnd, sec, f"wage_{unit}_farmhh", fh.median(), len(fh))
        # village test: household MPL per day vs median farm daily wage in the same cluster (>= 3 farm wage jobs)
        vw = J[J.sector == "AG"].groupby("clust_id").w_day.agg(["median", "size"])
        vw = vw[vw["size"] >= 3]["median"].rename("v_wage")
        for s in ("SUBS", "FARM"):
            m = mpl[(s, "ln_D")].merge(vw, left_on="clust_id", right_index=True, how="inner").dropna(subset=["mpl"])
            stat("W2", rnd, s, "village_below", 100 * (m.mpl < m.v_wage).mean(), len(m))
            stat("W2", rnd, s, "village_ratio", (m.mpl / m.v_wage).median(), len(m))
            stat("W2", rnd, s, "village_apl_below", 100 * (m.apl < m.v_wage).mean(), len(m))
        # W3 wage gaps
        terms = ["IND", "SERV"]
        specs = [("D1", "ln_w_day", terms, "district"), ("D2", "ln_w_day", terms + X_P, "district"),
                 ("HFE", "ln_w_day", terms + [x for x in X_P if x != "urban"], "hhid"),
                 ("H2", "ln_w_hour", terms + X_P, "district"), ("IK", "ln_w_day_ik", terms + X_P, "district"),
                 ("PFE", "ln_w_day", terms, "pid_r")]
        J = J.assign(pid_r=J.hhid.astype(str) + "_" + J.pid.astype(str))
        for name, y, xs, fe in specs:
            if fe == "district":
                d = J.dropna(subset=[y] + xs)
                xs2 = [x for x in xs if d[x].std() > 0]
                est, n, G = fe_ols(d, y, xs2, ["district"], "clust_id", B=B_DRAWS, test=terms)
                mean_ag = np.exp(d[d.sector == "AG"][y]).median()
            else:
                d = J.copy()
                if fe == "pid_r":   # persons with wage jobs in at least two sectors
                    ns = d.groupby("pid_r").sector.transform("nunique")
                    d = d[ns >= 2]
                mean_ag = np.exp(d[d.sector == "AG"][y]).median()
                d = within(d, y, xs, fe)
                xs2 = [x for x in xs if d[x].std() > 1e-9]
                est, n, G = fe_ols(d, y, xs2, [], "clust_id", B=B_DRAWS, test=[t for t in terms if t in xs2])
                n_groups = d[fe].nunique()
            record("W3", rnd, "ALL", name, est, n, G, {"med_ag": mean_ag,
                                                      "groups": n_groups if fe != "district" else np.nan})
            log(f"W3 {rnd} {name}: IND={est.coef.get('IND', np.nan):.3f} SERV={est.coef.get('SERV', np.nan):.3f} n={n}")
        # W4 annual earnings decomposition: ln E = ln w + ln dpw + ln months + ln 4.33 (exact, same sample)
        Jd = J.dropna(subset=["ln_E", "ln_w_day", "ln_dpw", "ln_months"] + X_P).copy()
        xh = terms + [x for x in X_P if x != "urban"]
        for y in W4_LOG + W4_LEV:
            est, n, G = fe_ols(Jd, y, terms + X_P, ["district"], "clust_id", B=B_DRAWS, test=terms)
            record("W4", rnd, "DFE", y, est, n, G, {"mean_ag": Jd[Jd.sector == "AG"][y].mean()})
            dw = within(Jd, y, xh, "hhid")
            est, n, G = fe_ols(dw, y, xh, [], "clust_id", B=B_DRAWS, test=terms)
            record("W4", rnd, "HFE", y, est, n, G, {"groups": dw.hhid.nunique()})
        log(f"W4 {rnd}: n={len(Jd)}")
        # W4 levels: medians by sector and Shapley split of the product-of-medians gap (rate, days/week, months)
        med = Jd.groupby("sector")[["w_day", "dpw", "months_e", "E"]].median()
        mean_E = Jd.groupby("sector").E.mean()
        for sec in ("AG", "IND", "SERV"):
            m = med.loc[sec]
            stat("W4L", rnd, sec, "w", m.w_day); stat("W4L", rnd, sec, "dpw", m.dpw)
            stat("W4L", rnd, sec, "months", m.months_e); stat("W4L", rnd, sec, "E_med", m.E)
            stat("W4L", rnd, sec, "E_mean", mean_E[sec]); stat("W4L", rnd, sec, "n", (Jd.sector == sec).sum())
            stat("W4L", rnd, sec, "E_prod", m.w_day * m.dpw * WEEKS * m.months_e)
            if sec != "AG":
                for k, v in shapley(med.loc["AG", ["w_day", "dpw", "months_e"]].values,
                                    m[["w_day", "dpw", "months_e"]].values).items():
                    stat("W4L", rnd, sec, f"sh_{k}", v)
        # W5 contract type
        Jc = J[J.contract.notna()].copy()
        Jc["FIXED"] = Jc.contract.eq("FIXED").astype(float); Jc["PERM"] = Jc.contract.eq("PERM").astype(float)
        for sec in ("AG", "IND", "SERV"):
            x = Jc[Jc.sector == sec]
            for c in ("DAILY", "FIXED", "PERM"):
                xc = x[x.contract == c]
                stat("W5D", rnd, sec, c, 100 * len(xc) / len(x), len(xc), w=xc.w_day.median(), dpw=xc.dpw.median(),
                     months=xc.months_e.median(), E=xc.E.median(), tax=100 * xc.tax.mean())
        ct = ["FIXED", "PERM"]
        w5 = [("C1", "ln_w_day", ct + X_P, "district", Jc), ("C2", "ln_w_day", ct + terms + X_P, "district", Jc),
              ("C3", "ln_w_day", terms + X_P, "district", Jc[Jc.contract == "DAILY"]),
              ("C4", "ln_E", ct + terms + X_P, "district", Jc), ("C5", "E_k", ct + terms + X_P, "district", Jc),
              ("C6", "ln_w_day", ct + terms + [x for x in X_P if x != "urban"], "hhid", Jc)]
        for name, y, xs, fe, d in w5:
            foc = [t for t in ct + terms if t in xs]
            if fe == "district":
                d = d.dropna(subset=[y] + xs)
                est, n, G = fe_ols(d, y, xs, ["district"], "clust_id", B=B_DRAWS, test=foc)
                grp = np.nan
            else:
                d = within(d, y, xs, fe); grp = d[fe].nunique()
                xs = [x for x in xs if d[x].std() > 1e-9]
                est, n, G = fe_ols(d, y, xs, [], "clust_id", B=B_DRAWS, test=[t for t in foc if t in xs])
            record("W5", rnd, "ALL", name, est, n, G, {"groups": grp})
            log(f"W5 {rnd} {name}: " + " ".join(f"{t}={est.coef[t]:.3f}" for t in foc if t in est.index) + f" n={n}")
        # W6 rationing within the household: farm-wage members vs their own household's MPL
        ag = J[(J.sector == "AG") & (J.farm_hh == 1)].copy()
        ag["wage_days"] = ag.dpw * WEEKS * ag.months_e
        mem = ag.groupby(["hhid", "pid"]).agg(w_day=("w_day", "median"), w_hour=("w_hour", "median"),
                                              wage_days=("wage_days", "sum"), wage_months=("months_e", "sum"),
                                              dpw=("dpw", "median")).reset_index()
        mem = mem.merge(pdays[pdays["round"] == rnd][["hhid", "pid", "own_days"]], on=["hhid", "pid"], how="left")
        mem["own_days"] = mem.own_days.fillna(0)
        for s in ("FARM",):
            md = mpl[(s, "ln_D")][["hhid", "mpl", "apl"]].rename(columns={"mpl": "mpl_d", "apl": "apl_d"})
            mh = mpl[(s, "ln_H")][["hhid", "mpl"]].rename(columns={"mpl": "mpl_h"})
            x = mem.merge(md, on="hhid", how="inner").merge(mh, on="hhid", how="left")
            hhx = x.groupby("hhid").agg(w_day=("w_day", "median"), mpl_d=("mpl_d", "first"),
                                        apl_d=("apl_d", "first")).reset_index()
            xh = x.dropna(subset=["w_hour", "mpl_h"])
            st = {"members": len(x), "households": len(hhx),
                  "below_day": 100 * (hhx.mpl_d < hhx.w_day).mean(), "ratio_day": (hhx.mpl_d / hhx.w_day).median(),
                  "apl_below_day": 100 * (hhx.apl_d < hhx.w_day).mean(),
                  "below_hour": 100 * (xh.mpl_h < xh.w_hour).mean(), "ratio_hour": (xh.mpl_h / xh.w_hour).median(),
                  "n_hour": len(xh), "w_day": x.w_day.median(), "mpl_day": hhx.mpl_d.median(),
                  "wage_days": x.wage_days.median(), "wage_months": x.wage_months.median(), "dpw": x.dpw.median(),
                  "also_own": 100 * (x.own_days > 0).mean(), "own_days": x[x.own_days > 0].own_days.median(),
                  "total_days": (x.wage_days + x.own_days).median(),
                  "own_lost": (x[(x.own_days > 0)].own_days * (x[(x.own_days > 0)].w_day -
                                                              x[(x.own_days > 0)].mpl_d)).median()}
            for k, v in st.items():
                stat("W6", rnd, s, k, v)
            # comparison: farm households with no farm-wage member
            other = mpl[(s, "ln_D")][~mpl[(s, "ln_D")].hhid.isin(ag.hhid)]
            stat("W6", rnd, s, "mpl_day_nowage", other.mpl.median(), len(other))
            log(f"W6 {rnd} {s}: {st}")
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


# ---------------------------------------------------------------------------------------------------------------- tex
_wrap, _fmt = S._wrap, S._fmt


def _get(res, table, rnd, sample, outcome, term=None):
    q = res[(res.table == table) & (res["round"] == rnd) & (res["sample"] == sample) & (res.outcome == outcome)]
    if term is not None:
        q = q[q.term == term]
    return q.iloc[0] if len(q) else None


def _rows(res, table, cols, terms, labels, d=3, pval=True):
    lines = []
    for t, lab in zip(terms, labels):
        cs = [aer_tex.cells(_get(res, table, rn, s, o, t), d, pval) for rn, s, o in cols]
        if all(c[0] == "" for c in cs):
            continue
        for i in range(3 if pval else 2):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    return lines


def _foot(res, table, cols, items):
    return [f"{name} & " + " & ".join("" if _get(res, table, rn, s, o) is None else f(_get(res, table, rn, s, o))
                                      for rn, s, o in cols) + r" \\" for name, f in items]


COMMON = (r"OLS, unweighted. Standard errors clustered by EICV sampling cluster (village) in parentheses; wild cluster "
          r"restricted bootstrap p-values (Webb weights, 999 draws) in brackets for the focal terms; stars use those "
          r"p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")
RL = {r: S.ROUNDS[r]["label"] for r in S.ROUNDS}


# ---------------------------------------------------------------------------------------------------- landcrops
def section_landcrops():
    """Per household and round: number of parcels cultivated in the last 12 months, and large-crop output in kg
    valued at fixed prices (EICV5 national median sale price per kg of each crop), a quantity index with no price
    change between rounds."""
    r5 = S.ROUNDS["EICV5"]
    L5 = S._read("EICV5", "large", ["hhid", r5["crop"], r5["l_price"], r5["l_sold_kg"]])
    price = (pd.DataFrame({"crop": S._num(L5[r5["crop"]]),
                           "p": S._num(L5[r5["l_price"]]).where(S._num(L5[r5["l_sold_kg"]]) > 0)})
             .dropna().groupby("crop").p.median())
    log("EICV5 national median price per kg: " + ", ".join(f"{int(c)}={v:.0f}" for c, v in price.items()
                                                             if c in FIXED_CROPS))
    out = []
    for rnd in S.ROUNDS:
        r = S.ROUNDS[rnd]
        pc = S._read(rnd, "parcels", ["hhid", r["cultivated"]])
        npar = pc[S._num(pc[r["cultivated"]]).eq(1)].groupby("hhid").size().rename("n_parcels")
        L = S._read(rnd, "large", ["hhid", r["crop"], r["l_kg"]])
        L = pd.DataFrame({"hhid": L.hhid, "crop": S._num(L[r["crop"]]), "kg": S._num(L[r["l_kg"]])})
        L = L[L.crop.isin(FIXED_CROPS)]
        L["q_fixed"] = L.kg * L.crop.map(price)
        q = L.groupby("hhid").agg(kg_large=("kg", lambda v: v.sum(min_count=1)),
                                  Q_fixed=("q_fixed", lambda v: v.sum(min_count=1)))
        d = pd.concat([npar, q], axis=1)
        d.index.name = "hhid"
        out.append(d.reset_index().assign(round=rnd))
        log(f"{rnd}: parcels per cultivating household {npar.mean():.2f}; households with large crops {len(q):,}")
    d = pd.concat(out, ignore_index=True)
    d.to_parquet(LANDC_X, index=False)
    log(f"-> {LANDC_X} ({len(d):,})")


# ------------------------------------------------------------------------------------------------------- rounds
def section_rounds():
    """W2D: why output per family farm day is lower in EICV5 than in EICV4. Pooled rounds, real 2017 RWF.
    Y_h = a + d EICV5_h + e_h (raw) and Y_h = a_district + a_month + d EICV5_h + Z_h'g + e_h (controls), for each
    component of ln(Q/D); on one sample the d's add up through the identities above. Also the ratio-of-means
    (aggregate) version, which weights households by their size instead of equally."""
    start = len(ROWS)
    hh = (S._logs(pd.read_parquet(S.EXTRACT)).merge(pd.read_parquet(FAM_X), on=["hhid", "round"], how="left")
          .merge(pd.read_parquet(CROP_X)[["hhid", "round", "int_month"]], on=["hhid", "round"], how="left")
          .merge(pd.read_parquet(LANDC_X), on=["hhid", "round"], how="left"))
    real = 1 / hh["round"].map(DEFL)                    # nominal RWF -> 2017 RWF
    hh["Q_r"] = hh.Q * real
    lg = lambda v: np.log(v.where(v > 0))
    with np.errstate(divide="ignore"):
        hh["r_lnQ"] = lg(hh.Q_r); hh["r_lnD"] = lg(hh.D_fam); hh["r_lnAPL"] = hh.r_lnQ - hh.r_lnD
        hh["r_lnLand"] = lg(hh.Land); hh["r_lnYield"] = hh.r_lnQ - hh.r_lnLand
        hh["r_lnNP"] = lg(hh.n_parcels); hh["r_lnPS"] = hh.r_lnLand - hh.r_lnNP
        hh["r_lnPM"] = lg(hh.Lfam); hh["r_lnDPW"] = hh.r_lnD - hh.r_lnPM - np.log(WEEKS)
        hh["r_lnQl"] = lg(hh.Q_large * real); hh["r_lnQf"] = lg(hh.Q_fixed)
    hh["EICV5"] = hh["round"].eq("EICV5").astype(float)
    hh["one"] = 1.0
    zs = list(S.Z_COLS)
    main_y = [y for y, _, _ in W2D_Y]
    for s in ("SUBS", "FARM"):
        d = pd.concat([S.samples(hh[hh["round"] == rn])[s] for rn in S.ROUNDS])
        d = d.dropna(subset=main_y + zs + ["district", "int_month"]).reset_index(drop=True)
        chk = d.dropna(subset=["r_lnQl", "r_lnQf"]).reset_index(drop=True)
        for tag, dd, ys in [("main", d, main_y), ("chk", chk, [y for y, _ in W2D_CHK])]:
            nr = dd.groupby("round").size()
            for y in ys:
                for spec in ("RAW", "CTRL"):
                    if spec == "RAW":
                        est, n, G = fe_ols(dd, y, ["EICV5", "one"], [], "clust_id", B=B_DRAWS, test=["EICV5"])
                    else:
                        est, n, G = fe_ols(dd, y, ["EICV5"] + zs, ["district", "int_month"], "clust_id",
                                           B=B_DRAWS, test=["EICV5"])
                    record("W2D", "POOLED", f"{s}_{spec}_{tag}", y, est.loc[["EICV5"]], n, G,
                           {"n5": nr.get("EICV5", 0), "n4": nr.get("EICV4", 0)})
            log(f"W2D {s} {tag}: n={len(dd):,} ({nr.to_dict()})")
        # aggregate (ratio of means) decomposition, same main sample
        for rn in S.ROUNDS:
            g = d[d["round"] == rn]
            m = g[["Q_r", "Land", "n_parcels", "D_fam", "Lfam"]].mean()
            vals = {"Q": m.Q_r, "Land": m.Land, "P": m.n_parcels, "PS": m.Land / m.n_parcels,
                    "Yield": m.Q_r / m.Land, "D": m.D_fam, "PM": m.Lfam, "DPW": m.D_fam / (WEEKS * m.Lfam),
                    "APL": m.Q_r / m.D_fam, "Q_med": g.Q_r.median(), "Land_med": g.Land.median(),
                    "D_med": g.D_fam.median(), "APL_med": (g.Q_r / g.D_fam).median()}
            for k, v in vals.items():
                stat("W2A", rn, s, k, v, len(g))
    pd.DataFrame(ROWS[start:]).to_csv(ROUNDS_CSV, index=False)
    log(f"-> {ROUNDS_CSV}")


def section_tex():
    res = pd.read_csv(RESULTS)
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.5in,landscape]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb}", r"\renewcommand{\arraystretch}{0.9}",
           r"\begin{document}"]
    zs = S.Z_COLS; zl = [S.ZLAB[z] for z in zs]

    # W1
    cols = [(rn, s, X) for rn in S.ROUNDS for s in ("SUBS", "FARM") for X in ("ln_D", "ln_H")]
    head = [rf" & \multicolumn{{4}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{4}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(S.SLAB[s] for _, s, _ in cols) + r" \\",
            " & " + " & ".join("Days" if X == "ln_D" else "Hours" for _, _, X in cols) + r" \\",
            " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    body = []
    for X, lab in [("ln_D", r"$\ln D^{fam}_h$ (family farm days)"), ("ln_H", r"$\ln H^{fam}_h$ (family farm hours)")]:
        body += _rows(res, "W1", cols, [X], [lab])
    body += _rows(res, "W1", cols, ["ln_Land"] + zs, [r"$\ln\text{Land}_h$"] + zl, pval=False)
    body += [r"\midrule"] + _foot(res, "W1", cols, [
        (r"First stage: coef. on $\ln N^{16\text{--}64}_h$", lambda r: f"{r.fs_coef:.3f} ({r.fs_se:.3f})"),
        ("First-stage F", lambda r: f"{r.fs_F:.0f}"),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Crop Production Function with Family Labour in Days and Hours, 2SLS (W1)",
                 r"$\ln Q_h=\alpha_{d(h)}+\alpha_X\ln X_h+\lambda\ln\text{Land}_h+Z_h'\gamma+\varepsilon_h,\quad "
                 r"X\in\{D^{fam},H^{fam}\}$", 8, head, body,
                 r"Households outside Kigali City that cultivated land and report a positive harvest value. 2SLS: the "
                 r"family labour measure is instrumented by $\ln N^{16\text{--}64}_h$ (members aged 16--64); district "
                 r"and interview-month fixed effects; standard errors clustered by village; conventional cluster-robust p-values in brackets "
                 r"for the labour and land terms. $D^{fam}_h$ ($H^{fam}_h$): sum over own-farm jobs of months $\times$ "
                 r"4.33 $\times$ days (hours) per week; days and hours per week from the last 7 days, or the round "
                 r"median for jobs not worked that week. " + S.SAMPNOTE + S.ZNOTE)

    # W1T translog
    cols = [(rn, s, "ln_Q") for rn in S.ROUNDS for s in ("SUBS", "FARM")]
    head = [rf" & \multicolumn{{2}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{2}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            " & " + " & ".join(S.SLAB[s] for _, s, _ in cols) + r" \\", r" & (1) & (2) & (3) & (4) \\"]
    tl = [("lnD_c", r"$\tilde d_h=\ln D^{fam}_h-\overline{\ln D}$ ($\beta_D$)"),
          ("lnD2", r"$\tfrac12\tilde d_h^2$ ($\beta_{DD}$)"), ("lnDL", r"$\tilde d_h\,\tilde l_h$ ($\beta_{DL}$)"),
          ("lnL_c", r"$\tilde l_h=\ln\text{Land}_h-\overline{\ln\text{Land}}$")]
    body = _rows(res, "W1T", cols, [t for t, _ in tl], [l for _, l in tl])
    body += _rows(res, "W1T", cols, ["lnL2"] + zs, [r"$\tfrac12\tilde l_h^2$"] + zl, pval=False)
    body += [r"\midrule"] + _foot(res, "W1T", cols, [
        (r"Cobb-Douglas test $\beta_{DD}=\beta_{DL}=0$: $\chi^2_2$ [p]", lambda r: f"{r.cd_wald:.2f} [{r.cd_p:.3f}]"),
        (r"First-stage F: $\tilde d$, $\tfrac12\tilde d^2$, $\tilde d\tilde l$",
         lambda r: f"{r.fs_F_lnD:.0f}, {r.fs_F_lnD2:.0f}, {r.fs_F_lnDL:.0f}"),
        (r"Median household elasticity $\hat e_h$", lambda r: f"{r.e_med:.3f}"),
        (r"Households with $\hat e_h\le 0$ (\%)", lambda r: f"{r.e_neg:.1f}"),
        ("Median MPL / median farm wage (RWF per day)", lambda r: f"{_fmt(r.mpl_med)} / {_fmt(r.farm_wage)}"),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    qb = []
    for rn in S.ROUNDS:
        for s in ("SUBS", "FARM"):
            qb.append(rf"\multicolumn{{5}}{{l}}{{\textit{{{RL[rn]}, {S.SLAB[s].lower()}: by quintile of family days per are}}}} \\")
            for q in range(1, 6):
                r = _get(res, "W1T_Q", rn, s, f"q{q}")
                qb.append(rf"\quad Q{q} & {r.dpa:.1f} & {r.coef:.3f} ({r.se:.3f}) & {_fmt(r.mpl)} & {r.below:.0f} \\")
    out += _wrap("Translog Crop Production Function, 2SLS (W1T)",
                 r"$\ln Q_h=\alpha_{d(h)}+\mu_{m(h)}+\beta_D\tilde d_h+\tfrac12\beta_{DD}\tilde d_h^2+\beta_{DL}\tilde d_h"
                 r"\tilde l_h+\lambda\tilde l_h+\tfrac12\lambda_{LL}\tilde l_h^2+Z_h'\gamma+\varepsilon_h,\quad "
                 r"\hat e_h=\beta_D+\beta_{DD}\tilde d_h+\beta_{DL}\tilde l_h$", 4, head, body,
                 r"Households outside Kigali City; family labour in days. Logs centred at sample means, so $\beta_D$ is "
                 r"the labour elasticity at the mean. 2SLS: $\tilde d$, $\tfrac12\tilde d^2$ and $\tilde d\tilde l$ "
                 r"instrumented by $\tilde n$, $\tfrac12\tilde n^2$ and $\tilde n\tilde l$, with $\tilde n$ the centred "
                 r"$\ln N^{16\text{--}64}_h$. District and interview-month fixed effects; standard errors clustered by "
                 r"village; conventional cluster-robust p-values in brackets for the production terms. First-stage F: "
                 r"cluster-robust Wald test of the three excluded instruments in each first stage, divided by 3. "
                 r"Household MPL $=\hat e_h\,Q_h/D^{fam}_h$. Elasticity and MPL by labour intensity: next table. "
                 r"Samples as in Table W1. " + S.ZNOTE)
    out += _wrap("Translog: Elasticity and MPL by Labour Intensity (W1T, continued)",
                 r"$\hat e=\beta_D+\beta_{DD}\tilde d+\beta_{DL}\tilde l$ at each quintile's medians", 4,
                 [r" & Median days/are & $\hat e$ at median (s.e.) & Median MPL (RWF/day) & \% MPL $<$ farm wage \\"],
                 qb,
                 r"Estimates from the translog table (same samples and specification). Households grouped by quintile "
                 r"of family farm days per are cultivated. $\hat e$ evaluated at the quintile's median $\tilde d$ and "
                 r"$\tilde l$ (delta-method s.e.); median household MPL $=\hat e_h Q_h/D^{fam}_h$ within the quintile; "
                 r"farm wage = round median daily farm wage. In the own-farm-only sample the curvature terms are weakly "
                 r"identified (first-stage F for $\tfrac12\tilde d^2$ of 3--12) and Cobb-Douglas is not rejected, so the "
                 r"fall in MPL across quintiles there comes from the average product, not from a falling elasticity.")

    # W1C crop-mix robustness, one table per round
    W1C_COLS = ["FE_D", "FE_DM", "CROPSH"] + [f"MAIN_{g}" for g in ["banana", "pulse", "sweetpot", "cereal", "cassava",
                                                                     "potato", "other"]]
    shl = [f"Share {CROP_LAB[g].split(' (')[0].lower()}" for g in CROP_G]
    for rn in S.ROUNDS:
        cols = [(rn, "FARM", c) for c in W1C_COLS]
        head = [r" & \multicolumn{3}{c}{All farm households} & \multicolumn{7}{c}{By main crop} \\",
                r"\cmidrule(lr){2-4}\cmidrule(lr){5-11}",
                r" & District FE & + Month FE & + Crop shares & Banana & Pulses & Sweet potato & Cereals & Cassava & "
                r"Irish potato & Other \\",
                " & " + " & ".join(f"({i})" for i in range(1, 11)) + r" \\"]
        body = _rows(res, "W1C", cols, ["ln_D"], [r"$\ln D^{fam}_h$ (family farm days)"])
        body += _rows(res, "W1C", cols, ["ln_Land"] + zs + [f"sh_{g}" for g in CROP_G],
                      [r"$\ln\text{Land}_h$"] + zl + shl, pval=False)
        body += [r"\midrule", "Interview-month FE & No" + " & Yes" * 9 + r" \\"] + _foot(res, "W1C", cols, [
            (r"First stage: coef. on $\ln N^{16\text{--}64}_h$", lambda r: f"{r.fs_coef:.3f} ({r.fs_se:.3f})"),
            ("First-stage F", lambda r: f"{r.fs_F:.0f}"),
            ("Median MPL (RWF per day)", lambda r: _fmt(r.mpl_med)),
            ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
        out += _wrap(f"Production Function Robustness: Interview Month and Crop Mix, {RL[rn]} (W1C)",
                     r"$\ln Q_h=\alpha_{d(h)}+\mu_{m(h)}+\alpha_D\ln D^{fam}_h+\lambda\ln\text{Land}_h+Z_h'\gamma"
                     r"\;[+\textstyle\sum_c\theta_c s_{ch}]+\varepsilon_h$", 10, head, body,
                     r"All farm households outside Kigali City. 2SLS: $\ln D^{fam}_h$ instrumented by "
                     r"$\ln N^{16\text{--}64}_h$; district fixed effects in all columns, interview-month fixed effects "
                     r"$\mu_{m(h)}$ in (2)--(10); standard errors clustered by village; conventional cluster-robust "
                     r"p-values in brackets for the labour and land terms. $s_{ch}$: share of crop group $c$ in harvest "
                     r"value $Q_h$ (omitted: other crops -- vegetables, fruit, yam, oilseeds). Main crop: the group with "
                     r"the largest share; coffee (fewer than 300 households) has no column. Crop choice responds to "
                     r"household labour, so (3)--(10) are robustness checks. Median MPL: $\hat\alpha_D\times Q_h/D^{fam}_h$. "
                     + S.ZNOTE)

    # W2 levels
    cols = list(S.ROUNDS)
    def cell(rn, sample, outcome, d=0, fx=None):
        r = _get(res, "W2", rn, sample, outcome)
        k = 1 if fx is None else fx[rn]          # divide by the CPI deflator to get constant 2017 RWF
        return "" if r is None else f"{_fmt(r.coef / k, d)} [{_fmt(r.p25 / k, d)}, {_fmt(r.p75 / k, d)}]"
    def n_(rn, sample, outcome):
        r = _get(res, "W2", rn, sample, outcome)
        return "" if r is None else _fmt(r.obs)
    def level_panels(units, fx=None):
        """Per-day and per-hour panels of Table W2 (APL, MPL, wages by sector); fx deflates to 2017 RWF."""
        rows = []
        for unit, ulab, d in units:
            rows += [rf"\multicolumn{{5}}{{l}}{{\textit{{{ulab}}}}} \\"]
            for nm, sample, lab in [("APL", "SUBS", "Farm average product, own farm only"),
                                    ("MPL", "SUBS", "Farm MPL, own farm only"),
                                    ("APL", "FARM", "Farm average product, all farm"),
                                    ("MPL", "FARM", "Farm MPL, all farm")]:
                rows.append(f"\\quad {lab} & " + " & ".join(f"{cell(rn, sample, f'{nm}_{unit}', d, fx)} & "
                                                            f"{n_(rn, sample, f'{nm}_{unit}')}" for rn in cols) + r" \\")
            for sec in ("AG", "IND", "SERV"):
                rows.append(f"\\quad Wage, {SECTOR_LAB[sec].lower()} & " +
                            " & ".join(f"{cell(rn, sec, f'wage_{unit}', d, fx)} & {n_(rn, sec, f'wage_{unit}')}"
                                       for rn in cols) + r" \\")
            rows.append(r"\midrule")
        return rows
    body = level_panels([("day", "2017 RWF per day", 0), ("hour", "2017 RWF per hour", 0)], fx=DEFL)
    body += [r"\multicolumn{5}{l}{\textit{Price level}} \\",
             r"\quad Nominal RWF multiplied by (CPI 2017 / CPI survey year) & " + " & ".join(
                 f"{1 / DEFL[rn]:.3f} & " for rn in cols) + r" \\", r"\midrule"]
    rat = lambda rn, a, sa, b, sb: _fmt(_get(res, "W2", rn, sa, a).coef / _get(res, "W2", rn, sb, b).coef, 2)
    body += [r"\multicolumn{5}{l}{\textit{Ratios of medians (per day)}} \\",
             r"\quad Farm MPL / farm wage, own farm only & " + " & ".join(
                 rat(rn, "MPL_day", "SUBS", "wage_day", "AG") + " & " for rn in cols) + r" \\",
             r"\quad Farm MPL / farm wage, all farm & " + " & ".join(
                 rat(rn, "MPL_day", "FARM", "wage_day", "AG") + " & " for rn in cols) + r" \\",
             r"\quad Services wage / farm wage & " + " & ".join(
                 rat(rn, "wage_day", "SERV", "wage_day", "AG") + " & " for rn in cols) + r" \\",
             r"\quad Industry wage / farm wage & " + " & ".join(
                 rat(rn, "wage_day", "IND", "wage_day", "AG") + " & " for rn in cols) + r" \\",
             r"\quad Services wage / farm MPL, own farm only & " + " & ".join(
                 rat(rn, "wage_day", "SERV", "MPL_day", "SUBS") + " & " for rn in cols) + r" \\",
             r"\midrule", r"\multicolumn{5}{l}{\textit{Village test: farm households vs the median farm daily wage "
                          r"in their own village}} \\"]
    for s in ("SUBS", "FARM"):
        g = lambda rn, o: _get(res, "W2", rn, s, o)
        body.append(rf"\quad {S.SLAB[s]}: MPL below village farm wage (\%) & " + " & ".join(
            f"{_fmt(g(rn, 'village_below').coef, 1)} & {_fmt(g(rn, 'village_below').obs)}" for rn in cols) + r" \\")
        body.append(rf"\quad {S.SLAB[s]}: median MPL / village farm wage & " + " & ".join(
            f"{_fmt(g(rn, 'village_ratio').coef, 2)} & " for rn in cols) + r" \\")
        body.append(rf"\quad {S.SLAB[s]}: average product below village farm wage (\%) & " + " & ".join(
            f"{_fmt(g(rn, 'village_apl_below').coef, 1)} & " for rn in cols) + r" \\")
    head = [rf" & \multicolumn{{2}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{2}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}", r" & Median [p25, p75] & N & Median [p25, p75] & N \\"]
    out += _wrap("Farm Marginal Product and Wages by Sector, in Constant 2017 RWF (W2)",
                 r"Medians and interquartile ranges", 4, head, body,
                 r"Households and wage jobs outside Kigali City. Levels in constant 2017 RWF: EICV4 (dated 2014, the "
                 r"year its fieldwork ended) multiplied by the ratio of the Rwandan consumer price index in 2017 to "
                 r"2014 (World Bank WDI, FP.CPI.TOTL; 146.63 / 123.24 = 1.190); EICV5 (2017) unchanged. Ratios and the "
                 r"village test compare values within a round and do not depend on the deflator. Farm average product: "
                 r"harvest value $Q_h$ over family farm days (hours). Farm MPL: $\hat\alpha_X\times Q_h/X_h$, with "
                 r"$\hat\alpha_X$ the 2SLS elasticity of Table W1 for the same sample and unit. Wages: net cash wage of "
                 r"wage jobs (wage farm or wage non-farm status) of persons aged 16--64, converted to a daily rate by "
                 r"pay unit and days worked per week, trimmed at the 1st and 99th percentiles within round; hourly "
                 r"wages for jobs worked in the last 7 days. Sector by ISIC section of the job: agriculture (A), "
                 r"industry and construction (B--F), services (G--U, including domestic workers). Village test: "
                 r"households in EICV clusters with at least three farm wage jobs; village farm wage = median daily "
                 r"wage of those jobs. N: households (farm rows), jobs (wage rows), households in the village test.")

    # W2D why output per family day fell between rounds (pooled, real 2017 RWF)
    if ROUNDS_CSV.exists():
        out += tex_w2d(pd.read_csv(ROUNDS_CSV))

    # W3 wage gaps
    cols = [(rn, "ALL", s) for rn in S.ROUNDS for s in ("D1", "D2", "HFE", "H2", "IK", "PFE")]
    head = [rf" & \multicolumn{{6}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{6}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-7}\cmidrule(lr){8-13}",
            r" & Daily & Daily & Daily & Hourly & Daily + & Daily & Daily & Daily & Daily & Hourly & Daily + & Daily \\",
            r" & & & & & in-kind & & & & & & in-kind & \\",
            " & " + " & ".join(f"({i})" for i in range(1, 13)) + r" \\"]
    body = _rows(res, "W3", cols, ["IND", "SERV"], ["Industry and construction", "Services"])
    body += _rows(res, "W3", cols, X_P, [XLAB[x] for x in X_P], pval=False)
    fe = {"D1": "District", "D2": "District", "HFE": "Household", "H2": "District", "IK": "District",
          "PFE": "Person"}
    body += [r"\midrule", "Fixed effects & " + " & ".join(fe[s] for _, _, s in cols) + r" \\"] + _foot(
        res, "W3", cols, [
            ("Median farm wage (RWF)", lambda r: _fmt(r.med_ag)),
            ("Households / persons (FE groups)", lambda r: _fmt(r.groups)),
            ("Wage jobs (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Wage Gaps by Sector, Wage Jobs (W3)",
                 r"$\ln w_j=\alpha_{g(j)}+\beta_I\,\text{IND}_j+\beta_S\,\text{SERV}_j+X_i'\kappa+\varepsilon_j$",
                 12, head, body,
                 COMMON + r"Wage jobs of persons aged 16--64 in households outside Kigali City; agricultural wage "
                 r"jobs are the omitted sector. $w_j$: net cash wage per day (per hour; per day including in-kind "
                 r"payments). $\alpha_{g(j)}$: district, household or person fixed effects. Household and person fixed "
                 r"effects are removed by within-demeaning (singletons dropped); in (6) and (12) the sample is persons "
                 r"holding wage jobs in at least two sectors, so the gap compares the same person's wages across "
                 r"sectors. $X_i$: female, age bands (25--29 omitted), years of schooling, urban. ")
    out += tex_w4_w6(res, RL)
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n")
    log(f"-> {TEX}")


def tex_w2d(rr):
    """Tables W2D (household log decomposition of the round gap) and W2A (ratio-of-means version)."""
    cols = [(s, spec) for s in ("SUBS", "FARM") for spec in ("RAW", "CTRL")]
    g = lambda s, spec, tag, y: _get(rr, "W2D", "POOLED", f"{s}_{spec}_{tag}", y, "EICV5")
    head = [r" & \multicolumn{2}{c}{Own farm only} & \multicolumn{2}{c}{All farm} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            r" & No controls & Controls & No controls & Controls \\", r" & (1) & (2) & (3) & (4) \\"]
    body = [r"\multicolumn{5}{l}{\textit{A. Components of output per family farm day (households in Table W2)}} \\"]
    for y, lab, lev in W2D_Y:
        cs = [aer_tex.cells(g(s, sp, "main", y)) for s, sp in cols]
        ind = r"\quad" * (lev + 1)
        for i in range(3):
            body.append(f"{ind + ' ' + lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    foot = lambda tag: [
        "Households, EICV5 / EICV4 & " + " & ".join(
            f"{_fmt(g(s, sp, tag, 'r_lnQ').n5)} / {_fmt(g(s, sp, tag, 'r_lnQ').n4)}" for s, sp in cols) + r" \\",
        "Clusters & " + " & ".join(_fmt(g(s, sp, tag, "r_lnQ").clusters) for s, sp in cols) + r" \\"]
    body += foot("main") + [r"\midrule",
             r"\multicolumn{5}{l}{\textit{B. Price or quantity? Households that harvested large crops}} \\"]
    for y, lab in W2D_CHK:
        cs = [aer_tex.cells(g(s, sp, "chk", y)) for s, sp in cols]
        for i in range(3):
            body.append(f"{r'\quad ' + lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    body += foot("chk")
    zl = ", ".join(S.ZLAB[z].lower() if not S.ZLAB[z].startswith("Head") else S.ZLAB[z] for z in S.Z_COLS)
    out = _wrap("Why Output per Family Farm Day Is Lower in EICV5 than in EICV4: Household Decomposition (W2D)",
                r"$Y_h=\alpha+\delta\,\text{EICV5}_h+\varepsilon_h$ \ (1),(3);\quad "
                r"$Y_h=\alpha_{d(h)}+\alpha_{m(h)}+\delta\,\text{EICV5}_h+Z_h'\gamma+\varepsilon_h$ \ (2),(4)",
                4, head, body,
                r"Each cell: $\hat\delta$ from a separate regression on the two rounds pooled. Standard errors "
                r"clustered by village in parentheses; wild cluster bootstrap p-values (999 draws) in brackets; "
                r"*** $p<0.01$, ** $p<0.05$, * $p<0.1$. Controls: district ($d$) and interview-month ($m$) fixed "
                r"effects and $Z_h$ as in Table W1 (coefficients in the results file). Constant 2017 RWF (EICV4 "
                r"$\times$ 1.190, Rwandan CPI). Identities, exact on one sample: $\ln(Q/D)=\ln Q-\ln D$; "
                r"$\ln Q=\ln\text{Land}+\ln(Q/\text{Land})$; $\ln\text{Land}=\ln P+\ln(\text{Land}/P)$; "
                r"$\ln D=\ln L+\ln(D/4.33L)+\ln 4.33$; indented rows sum to the row above. $Q$: harvest value, all "
                r"crops; $D$: family farm days; $L$: family person-months; $P$: parcels cultivated. Panel B: crops "
                r"coded identically in both rounds (cereals, potato, pulses, sunflower, coffee; not banana, cassava, "
                r"sweet potato). $Q^{large}$: kg at each round's district median sale price, deflated; $Q^{fixed}$: kg "
                r"at the EICV5 national median price, so it moves only with quantities.")
    # W2A: ratio of means (households weighted by their size in Q, Land, D)
    rows = [("Q", "Harvest value $\\bar Q$ (2017 RWF)", 0), ("Land", r"Area cultivated $\overline{\text{Land}}$ (ares)", 1),
            ("P", r"Parcels $\bar P$", 2), ("PS", r"Area per parcel $\overline{\text{Land}}/\bar P$", 2),
            ("Yield", r"Harvest value per are $\bar Q/\overline{\text{Land}}$", 1),
            ("D", r"Family farm days $\bar D$", 0), ("PM", r"Family person-months $\bar L$", 1),
            ("DPW", r"Days per week $\bar D/4.33\bar L$", 1),
            ("APL", r"Output per family farm day $\bar Q/\bar D$", 0)]
    meds = [("Q_med", "Harvest value"), ("Land_med", "Area cultivated"), ("D_med", "Family farm days"),
            ("APL_med", r"Output per family farm day, $Q_h/D_h$")]
    v = lambda s, rn, k: _get(rr, "W2A", rn, s, k).coef
    def line(lab, k, d):
        cells = []
        for s in ("SUBS", "FARM"):
            a4, a5 = v(s, "EICV4", k), v(s, "EICV5", k)
            dd = 0 if a4 > 100 else 2
            cells += [_fmt(a4, dd), _fmt(a5, dd), f"{np.log(a5 / a4):.3f}"]
        return f"{r'\quad' * (d + 1)} {lab} & " + " & ".join(cells) + r" \\"
    head = [r" & \multicolumn{3}{c}{Own farm only} & \multicolumn{3}{c}{All farm} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
            r" & EICV4 & EICV5 & $\Delta\ln$ & EICV4 & EICV5 & $\Delta\ln$ \\"]
    body = [r"\multicolumn{7}{l}{\textit{Means, and ratios of means}} \\"] + [line(l, k, d) for k, l, d in rows]
    body += [r"\midrule", r"\multicolumn{7}{l}{\textit{Medians}} \\"] + [line(l, k, 0) for k, l in meds]
    body += [r"\midrule", "Households & " + " & ".join(
        f"{_fmt(_get(rr, 'W2A', 'EICV4', s, 'Q').obs)} & {_fmt(_get(rr, 'W2A', 'EICV5', s, 'Q').obs)} & "
        for s in ("SUBS", "FARM")) + r" \\"]
    out += _wrap("Why Output per Family Farm Day Is Lower in EICV5: Ratio-of-Means Decomposition (W2A)",
                 r"$\Delta\ln(\bar Q/\bar D)=\Delta\ln\overline{\text{Land}}+\Delta\ln(\bar Q/\overline{\text{Land}})"
                 r"-\Delta\ln\bar L-\Delta\ln(\bar D/4.33\bar L)$", 6, head, body,
                 r"Same households as Table W2D, panel A. Means over households in each round; $\Delta\ln$ = "
                 r"$\ln(\text{EICV5}/\text{EICV4})$. Ratios of means weight households by their output, land or "
                 r"days, where Table W2D weights them equally; within each panel the $\Delta\ln$ of the indented "
                 r"rows sum to the row above, and $\Delta\ln(\bar Q/\bar D)=\Delta\ln\bar Q-\Delta\ln\bar D$. "
                 r"Values in constant 2017 RWF (EICV4 $\times$ 1.190, Rwandan CPI). Medians do not decompose.")
    return out


def tex_w4_w6(res, RL):
    out = []
    rnds = list(S.ROUNDS)
    xh = [x for x in X_P if x != "urban"]
    ehead = lambda ys: [rf" & \multicolumn{{4}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{4}}{{c}}{{{RL['EICV4']}}} \\",
                        r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
                        " & " + " & ".join(W4_LAB[y] for _ in rnds for y in ys) + r" \\",
                        " & " + " & ".join(f"({i})" for i in range(1, 9)) + r" \\"]
    W4NOTE = (r"Wage jobs of persons aged 16--64 in households outside Kigali City; agricultural wage jobs omitted. "
              r"Annual earnings of the job $E_j=w_j\times d_j\times4.33\times m_j$: $w_j$ net cash wage per day, $d_j$ "
              r"days worked per week (last 7 days, or the round $\times$ sector median if the job was not worked that "
              r"week), $m_j$ months worked in the last 12 (0 months set to 0.5). In logs the identity is exact, so "
              r"within a panel the sector coefficients in the $w$, $d$ and $m$ columns sum to the $E$ column. ")
    for fe, flab, xs in [("DFE", "District Fixed Effects", X_P), ("HFE", "Household Fixed Effects", xh)]:
        for ys, ylab in [(W4_LOG, "Logs"), (W4_LEV, "Levels")]:
            cols = [(rn, fe, y) for rn in rnds for y in ys]
            body = _rows(res, "W4", cols, ["IND", "SERV"], ["Industry and construction", "Services"],
                         d=3 if ys is W4_LOG else 2)
            body += _rows(res, "W4", cols, xs, [XLAB[x] for x in xs], d=3 if ys is W4_LOG else 2, pval=False)
            items = [("Wage jobs (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))]
            if fe == "HFE":
                items = [("Households (FE groups)", lambda r: _fmt(r.groups))] + items
            else:
                items = [("Mean of $Y$, agricultural wage jobs", lambda r: f"{r.mean_ag:,.2f}")] + items
            body += [r"\midrule"] + _foot(res, "W4", cols, items)
            eq = (r"$Y_j=\alpha_{g(j)}+\beta_I\,\text{IND}_j+\beta_S\,\text{SERV}_j+X_i'\kappa+\varepsilon_j,\quad "
                  + (r"\ln E_j=\ln w_j+\ln d_j+\ln m_j+\ln 4.33$" if ys is W4_LOG else r"E_j=4.33\,w_jd_jm_j$"))
            out += _wrap(f"Annual Earnings Gap by Sector: Rate, Days and Months ({ylab}, {flab}) (W4)", eq, 8,
                         ehead(ys), body,
                         COMMON + W4NOTE + ("Household fixed effects removed by within-demeaning (singletons "
                                            "dropped); urban is absorbed. " if fe == "HFE" else "")
                         + r"$X_i$: female, age bands (25--29 omitted), years of schooling" +
                         (", urban." if fe == "DFE" else ".") + (" Levels: $E_j$ in thousands of RWF per year."
                                                                  if ys is W4_LEV else ""))
    # W4L medians and Shapley
    g = lambda rn, sec, o: _get(res, "W4L", rn, sec, o)
    rows = [("w", "Daily wage $w$ (RWF)", 0), ("dpw", "Days per week $d$", 0), ("months", "Months per year $m$", 1),
            ("E_prod", r"$4.33\,w\,d\,m$ at the medians (RWF/yr)", 0), ("E_med", "Median annual earnings (RWF/yr)", 0),
            ("E_mean", "Mean annual earnings (RWF/yr)", 0), ("n", "Wage jobs", 0)]
    body = [f"{lab} & " + " & ".join(_fmt(g(rn, sec, o).coef, dd) for rn in rnds for sec in ("AG", "IND", "SERV"))
            + r" \\" for o, lab, dd in rows]
    body += [r"\midrule", r"\multicolumn{7}{l}{\textit{Gap to agriculture in $4.33\,w\,d\,m$ (RWF/yr), Shapley "
                          r"split}} \\"]
    for k, lab in [("rate", "Daily wage"), ("days", "Days per week"), ("months", "Months per year")]:
        body.append(rf"\quad {lab} & " + " & ".join(
            "" if sec == "AG" else _fmt(g(rn, sec, f"sh_{k}").coef) for rn in rnds for sec in ("AG", "IND", "SERV"))
            + r" \\")
    body.append(r"\quad Total & " + " & ".join(
        "" if sec == "AG" else _fmt(g(rn, sec, "E_prod").coef - g(rn, "AG", "E_prod").coef)
        for rn in rnds for sec in ("AG", "IND", "SERV")) + r" \\")
    head = [rf" & \multicolumn{{3}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{3}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}", r" & Agriculture & Industry & Services & Agriculture & "
            r"Industry & Services \\"]
    out += _wrap("Annual Earnings in Levels: Medians and Decomposition (W4)", r"Medians by sector; Shapley split", 6,
                 head, body,
                 r"Wage jobs as in the W4 regressions (sample with non-missing person controls). Medians of each "
                 r"component by sector; annual earnings $E=4.33\,w\,d\,m$ per job. The product of the component "
                 r"medians is not the median of the product; the Shapley rows split the gap in that product between a "
                 r"sector and agriculture into the part due to each component, averaging over the six orders in which "
                 r"the components can be switched from the agricultural to the sector median. Means exceed medians "
                 r"because permanent, full-year jobs sit in the upper tail.")
    # W5 descriptive
    body = []
    for sec in ("AG", "IND", "SERV"):
        body.append(rf"\multicolumn{{13}}{{l}}{{\textit{{{SECTOR_LAB[sec]}}}}} \\")
        for c in ("DAILY", "FIXED", "PERM"):
            cells = []
            for rn in rnds:
                r = _get(res, "W5D", rn, sec, c)
                cells += [_fmt(r.coef, 1), _fmt(r.obs), _fmt(r.w), _fmt(r.dpw), _fmt(r.months), _fmt(r.E)]
            body.append(rf"\quad {CONTRACT_LAB[c]} & " + " & ".join(cells) + r" \\")
    head = [rf" & \multicolumn{{6}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{6}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-7}\cmidrule(lr){8-13}",
            r" & \% of sector & N & $w$ & $d$ & $m$ & $E$ & \% of sector & N & $w$ & $d$ & $m$ & $E$ \\"]
    tax = "; ".join(f"{SECTOR_LAB[sec].lower()} {_fmt(_get(res, 'W5D', 'EICV4', sec, 'PERM').tax, 0)}\\%"
                    for sec in ("AG", "IND", "SERV"))
    out += _wrap("Contract Type by Sector (W5)", r"Shares and medians", 12, head, body,
                 r"Wage jobs as in Table W3. Contract type from the wage module: daily worker; temporary, casual, "
                 r"seasonal or other; permanent. $w$: median daily wage (RWF); $d$: days per week; $m$: months per "
                 r"year; $E$: median annual earnings (RWF). Permanent jobs are paid mostly by the month, so their daily "
                 r"rate is monthly pay over about 26 days. Share of permanent jobs with tax deducted from pay (EICV4 "
                 r"only): " + tax + ".")
    # W5 regressions
    cols = [(rn, "ALL", c) for rn in rnds for c in ("C1", "C2", "C3", "C4", "C5", "C6")]
    head = [rf" & \multicolumn{{6}}{{c}}{{{RL['EICV5']}}} & \multicolumn{{6}}{{c}}{{{RL['EICV4']}}} \\",
            r"\cmidrule(lr){2-7}\cmidrule(lr){8-13}",
            r" & $\ln w$ & $\ln w$ & $\ln w$ & $\ln E$ & $E$ & $\ln w$ & $\ln w$ & $\ln w$ & $\ln w$ & $\ln E$ & $E$ "
            r"& $\ln w$ \\", r" & & & Daily only & & ('000) & & & & Daily only & & ('000) & \\",
            " & " + " & ".join(f"({i})" for i in range(1, 13)) + r" \\"]
    body = _rows(res, "W5", cols, ["FIXED", "PERM", "IND", "SERV"],
                 ["Temporary, casual or seasonal", "Permanent", "Industry and construction", "Services"])
    body += _rows(res, "W5", cols, X_P, [XLAB[x] for x in X_P], pval=False)
    fe = {"C1": "District", "C2": "District", "C3": "District", "C4": "District", "C5": "District", "C6": "Household"}
    body += [r"\midrule", "Fixed effects & " + " & ".join(fe[c] for _, _, c in cols) + r" \\"] + _foot(
        res, "W5", cols, [("Households (FE groups)", lambda r: _fmt(r.groups)),
                          ("Wage jobs (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    out += _wrap("Wages by Contract Type and Sector (W5)",
                 r"$Y_j=\alpha_{g(j)}+\delta_F\text{FIXED}_j+\delta_P\text{PERM}_j+\beta_I\text{IND}_j+\beta_S"
                 r"\text{SERV}_j+X_i'\kappa+\varepsilon_j$", 12, head, body,
                 COMMON + r"Wage jobs as in Table W3. Omitted: daily workers in agriculture. (3) and (9): daily "
                 r"workers only, so the sector gaps are among casual day labour. $E$: annual earnings of the job, "
                 r"$4.33\,w\,d\,m$ (levels in thousands of RWF). Household fixed effects removed by within-demeaning. "
                 r"$X_i$: female, age bands (25--29 omitted), years of schooling, urban (absorbed with household FE).")
    # W6 rationing
    g = lambda rn, o: _get(res, "W6", rn, "FARM", o)
    rows = [("households", "Farm households with a member in farm wage work", 0),
            ("members", "Members in farm wage work", 0),
            ("w_day", "Member's farm daily wage, median (RWF)", 0),
            ("mpl_day", "Household farm MPL per day, median (RWF)", 0),
            ("mpl_day_nowage", "Farm MPL per day, households with no farm-wage member (RWF)", 0),
            ("below_day", r"Households with MPL below the member's wage, per day (\%)", 1),
            ("ratio_day", "Median MPL / member's wage, per day", 2),
            ("apl_below_day", r"Households with average product below the member's wage (\%)", 1),
            ("below_hour", r"Members with MPL below their own wage, per hour (\%)", 1),
            ("ratio_hour", "Median MPL / own wage, per hour", 2),
            ("n_hour", "Members with an hourly wage (worked last 7 days)", 0),
            ("dpw", "Farm wage days per week, median", 0), ("wage_months", "Farm wage months per year, median", 1),
            ("wage_days", "Farm wage days per year, median", 0),
            ("also_own", r"Members who also work on the own farm (\%)", 1),
            ("own_days", "Own-farm days per year, median (if any)", 0),
            ("total_days", "Wage + own-farm days per year, median", 0),
            ("own_lost", r"Own-farm days $\times$ (wage $-$ MPL), median (RWF/yr)", 0)]
    body = [f"{lab} & " + " & ".join(_fmt(g(rn, o).coef, dd) for rn in rnds) + r" \\" for o, lab, dd in rows]
    head = [rf" & {RL['EICV5']} & {RL['EICV4']} \\"]
    out += _wrap("Rationing within the Household: Farm-Wage Workers and Their Own Farm's MPL (W6)",
                 r"Medians and shares", 2, head, body,
                 r"All-farm households (cultivating, positive harvest value, outside Kigali) with at least one member "
                 r"aged 16--64 holding an agricultural wage job. MPL per day (hour): $\hat\alpha_X Q_h/X_h$ from Table "
                 r"W1 (all farm, district and interview-month fixed effects). Member's wage: median daily (hourly) "
                 r"wage over the member's agricultural wage jobs; household comparison uses the median across its "
                 r"farm-wage members. Hourly comparison: members who worked for wages in the last 7 days. Farm wage "
                 r"days per year: $d\times4.33\times m$ summed over the member's agricultural wage jobs. Last row: the "
                 r"wage the member would earn on the days spent on the own farm, minus what those days add to output "
                 r"at the household's MPL; members with own-farm days only. If more wage days were available at the "
                 r"going wage, moving own-farm days to wage work would raise income; members do not, which is "
                 r"consistent with wage work being rationed (or with costs of wage work not observed here).")
    return out


# ------------------------------------------------------------------------------------------------------- slides
# Complete tables shown on annex slides: file stem -> caption of the table in micro-analysis/latex/lewis_wage_gap_tables.tex.
SLIDE_FULL = {
    "lewis_w1_full": "Crop Production Function with Family Labour in Days and Hours, 2SLS (W1)",
    "lewis_w3_full": "Wage Gaps by Sector, Wage Jobs (W3)",
    "lewis_w4_full": "Annual Earnings Gap by Sector: Rate, Days and Months (Logs, District Fixed Effects) (W4)",
    "lewis_w5_full": "Contract Type by Sector (W5)",
}


def _standalone(stem, table_lines):
    """One table as a standalone document in micro-analysis/latex/slide_tables/ (see slide_tables.py)."""
    log(f"-> {slide_tables.standalone(stem, table_lines)}")


def _full_table(caption):
    """One table of micro-analysis/latex/lewis_wage_gap_tables.tex, found by its caption."""
    return slide_tables.full_table(TEX, caption)


def section_slides():
    """Presentation tables. Reads the results file and the compiled tex; estimates nothing."""
    res = pd.read_csv(RESULTS)
    rn = "EICV5"
    yes = lambda cols, flags: " & ".join("Yes" if f else "No" for f in flags)

    # W1 on a slide: EICV5, the four columns of the full table, labour and land coefficients only.
    cols = [(rn, s, X) for s in ("SUBS", "FARM") for X in ("ln_D", "ln_H")]
    head = [" & " + " & ".join(S.SLAB[s] for _, s, _ in cols) + r" \\",
            " & " + " & ".join("Days" if X == "ln_D" else "Hours" for _, _, X in cols) + r" \\",
            r" & (1) & (2) & (3) & (4) \\"]
    body = []
    for X, lab in [("ln_D", r"$\ln D^{fam}_h$ (family farm days)"), ("ln_H", r"$\ln H^{fam}_h$ (family farm hours)")]:
        body += _rows(res, "W1", cols, [X], [lab])
    body += _rows(res, "W1", cols, ["ln_Land"], [r"$\ln\text{Land}_h$"], pval=False)
    # Median household MPL over the median farm wage, same unit as the column (medians from W2).
    def mpl_ratio(s, X):
        u = "day" if X == "ln_D" else "hour"
        return _get(res, "W2", rn, s, f"MPL_{u}").coef / _get(res, "W2", rn, "AG", f"wage_{u}").coef
    body += [r"\midrule", r"Household controls $Z_h$ & " + yes(cols, [True] * 4) + r" \\",
             "District and interview-month FE & " + yes(cols, [True] * 4) + r" \\",
             "Median MPL / median farm wage & " + " & ".join(f"{mpl_ratio(s, X):.2f}" for _, s, X in cols) + r" \\"]
    body += _foot(res, "W1", cols, [("First-stage F", lambda r: f"{r.fs_F:.0f}"),
                                    ("Households", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    _standalone("lewis_w1_slide", _wrap(
        "", r"$\ln Q_h=\alpha_{d(h)}+\alpha_X\ln X_h+\lambda\ln\text{Land}_h+Z_h'\gamma+\varepsilon_h,\quad "
        r"X\in\{D^{fam},H^{fam}\}$", 4, head, body,
        rf"{RL[rn]}, farm households outside Kigali City. 2SLS: family labor is instrumented by the log number of "
        r"members aged 16--64. Own farm only: no member has any job off the household's own farm. $Z_h$: "
        + ", ".join(S.ZLAB[z].lower() for z in S.Z_COLS) + r". MPL $=\hat\alpha_X Q_h/X_h$. Standard errors clustered by "
        r"village in parentheses; cluster-robust p-values in brackets; *** $p<0.01$, ** $p<0.05$, * $p<0.1$."))

    # W3 on a slide: EICV5, the six columns of the full table, sector coefficients only.
    specs = ("D1", "D2", "HFE", "H2", "IK", "PFE")
    cols = [(rn, "ALL", s) for s in specs]
    fe = {"D1": "District", "D2": "District", "HFE": "Household", "H2": "District", "IK": "District", "PFE": "Person"}
    head = [r" & Daily & Daily & Daily & Hourly & Daily + in-kind & Daily \\", r" & (1) & (2) & (3) & (4) & (5) & (6) \\"]
    body = _rows(res, "W3", cols, ["IND", "SERV"], ["Industry and construction", "Services"])
    body += [r"\midrule",
             r"Person controls $X_i$ & " + yes(cols, [_get(res, "W3", rn, "ALL", s, "school") is not None for s in specs])
             + r" \\", "Fixed effects & " + " & ".join(fe[s] for s in specs) + r" \\"]
    body += _foot(res, "W3", cols, [("Wage jobs", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    _standalone("lewis_w3_slide", _wrap(
        "", r"$\ln w_j=\alpha_{g(j)}+\beta_I\,\text{IND}_j+\beta_S\,\text{SERV}_j+X_i'\kappa+\varepsilon_j$", 6, head,
        body,
        rf"{RL[rn]}, wage jobs of persons aged 16--64 outside Kigali City. Log points against agricultural wage jobs. "
        r"$X_i$: female, age bands, years of schooling, urban. Column (6): persons with wage jobs in at least two "
        r"sectors, so the gap is within the same person. Standard errors clustered by village in parentheses; wild "
        r"cluster bootstrap p-values in brackets; *** $p<0.01$, ** $p<0.05$, * $p<0.1$."))

    # Complete tables for the annex slides, copied from the compiled tex.
    for stem, caption in SLIDE_FULL.items():
        _standalone(stem, _full_table(caption))


SECTIONS = {"build": section_build, "cropmix": section_cropmix, "reg": section_reg, "landcrops": section_landcrops,
            "rounds": section_rounds, "tex": section_tex, "slides": section_slides}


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
