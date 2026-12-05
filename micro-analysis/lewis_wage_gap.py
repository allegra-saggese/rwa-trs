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
       Village test: share of households whose MPL per day is below the median farm daily wage in their own village
       (EICV cluster with >= 3 farm wage jobs).
   W3  wage gaps, job level: ln w_j = a + b_I IND_j + b_S SERV_j + X_i'k + e_j  (AG omitted)
       (1) daily, district FE; (2) + person controls; (3) household FE + person controls; (4) hourly + controls;
       (5) daily cash + in-kind + controls; (6) person FE (persons holding wage jobs in two sectors).
       X_i: female, age bands (16-19, 20-24, 30-39, 40-49, 50-64; 25-29 omitted), years of schooling, urban.
   OLS, unweighted; standard errors clustered by EICV cluster (village); wild cluster restricted bootstrap p-values
   (Webb, 999 draws) on the sector terms. Household and person FE are removed by within-demeaning; the FE are nested
   in clusters, so no degrees-of-freedom correction is made for them (as xtreg).

Sections (python micro-analysis/lewis_wage_gap.py --list)
  build   wage-job and family-labour extracts -> data/harmonized/extracts/eicv_lewis_wagejobs.parquet,
          eicv_lewis_famdays.parquet
  cropmix interview month and crop-group value shares -> data/harmonized/extracts/eicv_lewis_cropmix.parquet
  reg     W1, W1C, W2, W3 -> output/tables/regressions/lewis_wage_gap.csv
  tex     docs/lewis_wage_gap_tables.tex (AER layout; compile with pdflatex)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "helpers"))
sys.path.insert(0, str(ROOT / "micro-analysis"))
import paths as P  # noqa: E402
from regression import fe_ols  # noqa: E402
import lewis_surplus_labour as S  # noqa: E402  (household extract, round dictionaries, readers, 2SLS)

JOBS_X = P.HARM_EXTRACTS / "eicv_lewis_wagejobs.parquet"
FAM_X = P.HARM_EXTRACTS / "eicv_lewis_famdays.parquet"
CROP_X = P.HARM_EXTRACTS / "eicv_lewis_cropmix.parquet"
RESULTS = P.TABLES_REG / "lewis_wage_gap.csv"
TEX = ROOT / "docs" / "lewis_wage_gap_tables.tex"

WEEKS = 52 / 12                    # 4.33 weeks per month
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


def log(msg):
    print(f"[lewis-wage] {msg}", flush=True)


def sector(isic):
    i = pd.to_numeric(isic, errors="coerce")
    return pd.Series(np.select([i.eq(1), i.between(2, 6), i.between(7, 21)], ["AG", "IND", "SERV"], ""),
                     index=isic.index)


def job_frame(rnd):
    r, w = S.ROUNDS[rnd], WAGE[rnd]
    cols = ["hhid", "pid", "s6bq15", "s6bq4b", r["months"], r["worked7"], r["hours"], w["days"], w["amt"], w["unit"],
            w["ik"], w["iku"]]
    j = S._read(rnd, "jobs", cols)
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
    fam_out, job_out = [], []
    for rnd in S.ROUNDS:
        j = job_frame(rnd)
        # family labour in days and hours (own-farm jobs)
        o = j[j.own].copy()
        md, mh = o.days7.median(), o.hours7.median()
        o["dpw"] = o.days7.fillna(md); o["hpw"] = o.hours7.fillna(mh)
        o["D"] = o.months * WEEKS * o.dpw; o["H"] = o.months * WEEKS * o.hpw
        f = o.groupby("hhid").agg(D_fam=("D", lambda v: v.sum(min_count=1)),
                                  H_fam=("H", lambda v: v.sum(min_count=1))).reset_index().assign(round=rnd)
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
    keep = ["round", "hhid", "pid", "clust_id", "district", "urban", "farm_hh", "age", "female", "school", "sector",
            "s6bq15", "months", "w7", "days7", "hours7", "dpw", "w_day", "w_day_ik", "w_hour"]
    jobs[keep].to_parquet(JOBS_X, index=False)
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
    for a, lo, hi in AGE_B:
        jobs[f"age_{a}"] = jobs.age.between(lo, hi).astype(float)
    jobs["IND"] = jobs.sector.eq("IND").astype(float)
    jobs["SERV"] = jobs.sector.eq("SERV").astype(float)
    with np.errstate(divide="ignore"):
        for c in ["w_day", "w_day_ik", "w_hour"]:
            jobs[f"ln_{c}"] = np.log(jobs[c].where(jobs[c] > 0))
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
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


# ---------------------------------------------------------------------------------------------------------------- tex
_st, _cells, _wrap, _fmt = S._st, S._cells, S._wrap, S._fmt


def _get(res, table, rnd, sample, outcome, term=None):
    q = res[(res.table == table) & (res["round"] == rnd) & (res["sample"] == sample) & (res.outcome == outcome)]
    if term is not None:
        q = q[q.term == term]
    return q.iloc[0] if len(q) else None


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
    return [f"{name} & " + " & ".join("" if _get(res, table, rn, s, o) is None else f(_get(res, table, rn, s, o))
                                      for rn, s, o in cols) + r" \\" for name, f in items]


COMMON = (r"OLS, unweighted. Standard errors clustered by EICV sampling cluster (village) in parentheses; wild cluster "
          r"restricted bootstrap p-values (Webb weights, 999 draws) in brackets for the focal terms; stars use those "
          r"p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")
RL = {r: S.ROUNDS[r]["label"] for r in S.ROUNDS}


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
          ("lnL_c", r"$\tilde l_h=\ln\text{Land}_h-\overline{\ln\text{Land}}$"), ("lnL2", r"$\tfrac12\tilde l_h^2$")]
    body = _rows(res, "W1T", cols, [t for t, _ in tl], [l for _, l in tl])
    body += _rows(res, "W1T", cols, zs, zl, pval=False)
    body += [r"\midrule"] + _foot(res, "W1T", cols, [
        (r"Cobb-Douglas test $\beta_{DD}=\beta_{DL}=0$: $\chi^2_2$ [p]", lambda r: f"{r.cd_wald:.2f} [{r.cd_p:.3f}]"),
        (r"First-stage F: $\tilde d$, $\tfrac12\tilde d^2$, $\tilde d\tilde l$",
         lambda r: f"{r.fs_F_lnD:.0f}, {r.fs_F_lnD2:.0f}, {r.fs_F_lnDL:.0f}"),
        (r"Median household elasticity $\hat e_h$", lambda r: f"{r.e_med:.3f}"),
        (r"Households with $\hat e_h\le 0$ (\%)", lambda r: f"{r.e_neg:.1f}"),
        ("Median MPL (RWF per day)", lambda r: _fmt(r.mpl_med)), ("Median farm wage (RWF per day)", lambda r: _fmt(r.farm_wage)),
        ("Households (observations)", lambda r: _fmt(r.obs)), ("Clusters", lambda r: _fmt(r.clusters))])
    qb = []
    for rn in S.ROUNDS:
        for s in ("SUBS", "FARM"):
            qb.append(rf"\multicolumn{{5}}{{l}}{{\textit{{{RL[rn]}, {S.SLAB[s].lower()}: by quintile of family days per are}}}} \\")
            for q in range(1, 6):
                r = _get(res, "W1T_Q", rn, s, f"q{q}")
                qb.append(rf"\quad Q{q} & {r.dpa:.1f} & {r.coef:.3f} ({r.se:.3f}) & {_fmt(r.mpl)} & {r.below:.0f} \\")
    body += [r"\midrule", r"\multicolumn{5}{l}{\textit{Panel B. Elasticity and MPL by labour intensity}} \\",
             r" & Median days/are & $\hat e$ at median (s.e.) & Median MPL & \% MPL $<$ farm wage \\"] + qb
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
                 r"Household MPL $=\hat e_h\,Q_h/D^{fam}_h$. Panel B: $\hat e$ evaluated at the quintile's median "
                 r"$\tilde d$ and $\tilde l$ (delta-method s.e.); farm wage = round median daily farm wage. "
                 + S.SAMPNOTE + S.ZNOTE)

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
    def cell(rn, sample, outcome, d=0):
        r = _get(res, "W2", rn, sample, outcome)
        return "" if r is None else f"{_fmt(r.coef, d)} [{_fmt(r.p25, d)}, {_fmt(r.p75, d)}]"
    def n_(rn, sample, outcome):
        r = _get(res, "W2", rn, sample, outcome)
        return "" if r is None else _fmt(r.obs)
    body = []
    for unit, ulab, d in [("day", "RWF per day", 0), ("hour", "RWF per hour", 0)]:
        body += [rf"\multicolumn{{5}}{{l}}{{\textit{{{ulab}}}}} \\"]
        for nm, sample, lab in [("APL", "SUBS", "Farm average product, own farm only"),
                                ("MPL", "SUBS", "Farm MPL, own farm only"),
                                ("APL", "FARM", "Farm average product, all farm"),
                                ("MPL", "FARM", "Farm MPL, all farm")]:
            body.append(f"\\quad {lab} & " + " & ".join(f"{cell(rn, sample, f'{nm}_{unit}', d)} & "
                                                        f"{n_(rn, sample, f'{nm}_{unit}')}" for rn in cols) + r" \\")
        for sec in ("AG", "IND", "SERV"):
            body.append(f"\\quad Wage, {SECTOR_LAB[sec].lower()} & " +
                        " & ".join(f"{cell(rn, sec, f'wage_{unit}', d)} & {n_(rn, sec, f'wage_{unit}')}"
                                   for rn in cols) + r" \\")
        body.append(r"\midrule")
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
    out += _wrap("Farm Marginal Product and Wages by Sector, in RWF (W2)", r"Medians and interquartile ranges", 4,
                 head, body,
                 r"Households and wage jobs outside Kigali City; nominal RWF of each survey. Farm average product: "
                 r"harvest value $Q_h$ over family farm days (hours). Farm MPL: $\hat\alpha_X\times Q_h/X_h$, with "
                 r"$\hat\alpha_X$ the 2SLS elasticity of Table W1 for the same sample and unit. Wages: net cash wage of "
                 r"wage jobs (wage farm or wage non-farm status) of persons aged 16--64, converted to a daily rate by "
                 r"pay unit and days worked per week, trimmed at the 1st and 99th percentiles within round; hourly "
                 r"wages for jobs worked in the last 7 days. Sector by ISIC section of the job: agriculture (A), "
                 r"industry and construction (B--F), services (G--U, including domestic workers). Village test: "
                 r"households in EICV clusters with at least three farm wage jobs; village farm wage = median daily "
                 r"wage of those jobs. N: households (farm rows), jobs (wage rows), households in the village test.")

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
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n")
    log(f"-> {TEX}")


SECTIONS = {"build": section_build, "cropmix": section_cropmix, "reg": section_reg, "tex": section_tex}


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
