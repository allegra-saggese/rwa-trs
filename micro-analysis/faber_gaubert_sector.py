"""
faber_gaubert_sector.py -- sector-level checks of the mechanisms in Faber and Gaubert (2019, AER), "Tourism and
Economic Development: Evidence from Mexico's Coastline".

Their model has three sectors: tourism services (T, sold to visitors), local non-traded services (S, bought by
residents out of local income) and traded goods (M, manufacturing). Their findings for Mexico: tourism raises local
employment and population, and traded-goods production rises with it (a local multiplier). Our base model has two
sectors (farming and services sold to tourists) and predicts that farm labour falls near a park gate. These tables ask
which sectors are larger near parks, and how the other sectors co-move with tourism work, in Rwanda. All are
cross-sectional correlations, one Census wave at a time. No change-over-time terms and no 2020-21 data. The
Establishment Census is not used: it is not reliable enough for this analysis.

Sector groups (industry of main work; adults 16+; ISIC Rev. 4 sections, 2002 mapped from Rev. 3 as in the Census
extract of sector_panel.py):
  tour        tourism industries: accommodation and food (I) + arts, entertainment and recreation (R)
  local_serv  other services: all services (G-U) minus the tourism industries. Labelled "Other services" in every
              table: the Census gives the industry of the job, not who buys the service, and some of these
              (transport, trade) also sell to visitors. The column name is kept so that saved results still load.
  trade       wholesale and retail trade (G); a subset of local_serv
  man         manufacturing (C)
  other_ind   other industry: mining, utilities, construction (B, D-F)
  farm        agriculture, forestry and fishing (A). In 2022 farming counts as work only if mainly for the market.
Outcomes are workers per 100 adults aged 16+ (Census-weighted), so sectors with no worker in a group stay in the sample.

Distance: each sector belongs to the catchment of the national park nearest its centroid, among the parks open at the
time (three before 2015, four in 2022); km_s is centroid to park boundary; bands B_bs = 1[km_s in 0-5, ..., 25-30],
30 km and over omitted (census_park_regressions.py::distance_panel).

FG1  Which sectors are larger near parks? (Census; 381 sectors outside Kigali City; one regression per wave and group)
         y^k_s = a_p(s) + sum_b d^k_b B_bs + l1 ln area_s + l2 ln adults_s + e_s
FG1R Robustness of FG1: the same regression dropping one park catchment at a time. The bands pool the parks, and
     only 5 sectors lie within 5 km of Akagera, 11 of Volcanoes and 22 of Nyungwe, so one park can carry a band.
FG2  Do other sectors co-move with tourism work? (Census; same sample)
         y^k_s = a_d(s) + m^k T_s + l2 ln adults_s + X_s'g + e_s
     T_s = tourism workers per 100 adults. (1) X = log area; (2) X = log area, log distance to a trunk or primary
     road, log distance to Kigali, elevation, slope, rainfall (z-scored). m^k = extra group-k workers per extra
     tourism worker. Faber and Gaubert: m > 0 for traded goods. Base model: m < 0 for farming.

Estimation: OLS; a_p catchment and a_d district fixed effects; standard errors clustered by district; wild cluster
restricted bootstrap p-values (Webb weights, 9,999 draws; helpers/regression.py::fe_ols) for every coefficient.

Sections (python micro-analysis/faber_gaubert_sector.py --list)
  build   sector panel -> data/harmonized/analysis-panels/sector_fg_census_groups.csv
  reg     FG1, FG1R, FG2 -> output/tables/regressions/faber_gaubert_sector.csv
  tex     docs/faber_gaubert_sector_tables.tex (compile with pdflatex)
  slides  docs/slide_tables/fg2_2012_slide (.tex and .pdf): FG2 for Census 2012, from the saved results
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
import census_park_regressions as C  # noqa: E402  (catchments, distance panel, geography controls)
import slide_tables  # noqa: E402

CENSUS_SUB = P.HARM_EXTRACTS / "census_sub.parquet"
GROUPS_PANEL = P.HARM_PANELS / "sector_fg_census_groups.csv"
RESULTS = P.TABLES_REG / "faber_gaubert_sector.csv"
TEX = ROOT / "docs" / "faber_gaubert_sector_tables.tex"

WAVES = (2002, 2012, 2022)
BANDS = C.DIST_BANDS
BTERMS = [f"B{lo}_{hi}" for lo, hi in BANDS]
BLABS = [f"{lo}--{hi} km" for lo, hi in BANDS]
GROUPS = [("tour", "Tourism industries"), ("local_serv", "Other services"), ("trade", "Trade"), ("man", "Manufacturing"),
          ("other_ind", "Other industry"), ("farm", "Farm")]
FG2_GROUPS = [g for g in GROUPS if g[0] != "tour"]
XVARS = C.XVARS                              # log area + five geography controls, z-scored over the 381 sectors
X_LABELS = {"log_area": "Log area", "log_adults": "Log adults 16+", "log_dist_road": "Log distance to road",
            "log_dist_kigali": "Log distance to Kigali", "elev_mean": "Elevation", "slope_mean": "Slope",
            "rain_mean": "Rainfall", "tour_p100": "Tourism-industry workers per 100 adults"}
ROWS = []


def log(msg):
    print(f"[faber-gaubert] {msg}", flush=True)


# ---------------------------------------------------------------------------- build
def build_census():
    """Sector x wave: workers per 100 adults 16+ by group. Adults, farm, services, tourism and non-farm come from the
    sector work panel used in every other table; manufacturing and trade are added from the Census extract."""
    d = pd.read_parquet(CENSUS_SUB, columns=["census_year", "census_sector", "census_age", "census_weight", "census_industry_isic"])
    d = d[d.census_age >= 16]
    s, w = d.census_industry_isic, d.census_weight
    g = pd.DataFrame({"sid": d.census_sector.astype(int), "wave": d.census_year.astype(int), "adults_sub": w,
                      "man": w * (s == 3), "trade": w * (s == 7), "tour_sub": w * s.isin([9, 18])})
    g = g.groupby(["sid", "wave"], as_index=False).sum()
    p = pd.read_csv(C.PANEL)[["sid", "wave", "adults", "nonfarm", "services", "tourism", "farm"]]
    p = p.merge(g, on=["sid", "wave"], validate="1:1")
    # the extract must reproduce the panel it is added to
    assert np.allclose(p.adults, p.adults_sub) and np.allclose(p.tourism, p.tour_sub), "Census extract and work panel disagree"
    p["tour"] = p.tourism
    p["local_serv"] = p.services - p.tourism
    p["other_ind"] = p.nonfarm - p.services - p.man
    assert (p[["local_serv", "other_ind"]].min() > -1e-6).all()
    for k, _ in GROUPS:
        p[f"{k}_p100"] = 100 * p[k] / p.adults
    keep = ["sid", "wave", "adults"] + [k for k, _ in GROUPS] + [f"{k}_p100" for k, _ in GROUPS]
    p[keep].to_csv(GROUPS_PANEL, index=False)
    nat = p.groupby("wave")[[k for k, _ in GROUPS]].sum().div(p.groupby("wave").adults.sum(), axis=0) * 100
    log(f"-> {GROUPS_PANEL}\nall 416 sectors, workers per 100 adults:\n{nat.round(2).to_string()}")


def section_build():
    P.HARM_PANELS.mkdir(parents=True, exist_ok=True)
    build_census()


# ---------------------------------------------------------------------------- regressions
def catchments() -> pd.DataFrame:
    """Sector x wave: catchment of the wave, distance bands, log area, log adults (381 sectors outside Kigali)."""
    d = C.distance_panel()[["sid", "wave", "district_id", "cat", "km", "log_area", "log_adults"]].copy()
    for (lo, hi), t in zip(BANDS, BTERMS):
        d[t] = ((d.km >= lo) & (d.km < hi)).astype(float)
    assert (d.groupby("wave").sid.nunique() == 381).all()
    return d


def record(table, period, outcome, spec, est, n, G, extra=None):
    for t, r in est.iterrows():
        ROWS.append({"table": table, "period": period, "outcome": outcome, "spec": spec, "term": t, "coef": r.coef,
                     "se": r.se, "p_wcb": r.p_wcb, "obs": n, "clusters": G, **(extra or {})})


def section_reg():
    cat = catchments()
    g = pd.read_csv(GROUPS_PANEL)
    x = C.controls()[["sid"] + XVARS]                  # z-scored geography; log_area here replaces the raw one in FG2
    far = (cat[BTERMS].sum(axis=1) == 0)
    cat["far"] = far
    # FG1: sector groups by distance band, per wave
    for y in WAVES:
        c = cat[cat.wave == y].merge(g[g.wave == y], on=["sid", "wave"], validate="1:1")
        cells = {f"n_{t}": int(c[t].sum()) for t in BTERMS}
        for k, _ in GROUPS:
            out = f"{k}_p100"
            est, n, G = fe_ols(c, out, BTERMS + ["log_area", "log_adults"], ["cat"], "district_id")
            record("FG1", y, k, "bands", est, n, G, {"mean_y": c[out].mean(), "mean_y_far": c.loc[c.far, out].mean(),
                                                    "share_zero": (c[out] == 0).mean(), **cells})
            log(f"FG1 {y} {k}: 0-5 km {est.loc['B0_5', 'coef']:+.3f} [{est.loc['B0_5', 'p_wcb']:.3f}], "
                f"mean beyond 30 km {c.loc[c.far, out].mean():.2f}")
        # FG1R: drop one park catchment at a time
        for drop in sorted(c.cat.unique()):
            s_ = c[c.cat != drop]
            for k, _ in GROUPS:
                est, n, G = fe_ols(s_, f"{k}_p100", BTERMS + ["log_area", "log_adults"], ["cat"], "district_id")
                record("FG1R", y, k, f"drop_{drop}", est, n, G, {"n_B0_5": int(s_.B0_5.sum())})
        # FG2: co-movement with tourism work, within district
        c2 = c.drop(columns="log_area").merge(x, on="sid", validate="1:1")
        for k, _ in FG2_GROUPS:
            out = f"{k}_p100"
            for spec, xs in (("1", ["tour_p100", "log_adults", "log_area"]), ("2", ["tour_p100", "log_adults"] + XVARS)):
                est, n, G = fe_ols(c2, out, xs, ["district_id"], "district_id")
                record("FG2", y, k, spec, est, n, G, {"mean_y": c2[out].mean(), "mean_T": c2.tour_p100.mean(),
                                                     "sd_T": c2.tour_p100.std()})
            log(f"FG2 {y} {k}: m {est.loc['tour_p100', 'coef']:+.2f} [{est.loc['tour_p100', 'p_wcb']:.3f}] with geography")
    P.TABLES_REG.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ROWS).to_csv(RESULTS, index=False)
    log(f"-> {RESULTS}")


# ---------------------------------------------------------------------------- tables
def _st(p):
    return "" if pd.isna(p) else "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def _cells(r, d):
    return f"{r.coef:.{d}f}{_st(r.p_wcb)}", f"({r.se:.{d}f})", f"[{r.p_wcb:.3f}]"


def _table(res, caption, eq, cols, terms, foot, notes, d=3):
    """cols: [(header, filter dict)]; terms: [(term, label)]; foot: [(label, function of the column's first row)].
    Every coefficient of every regression in the table is shown, with standard error and bootstrap p-value."""
    sub = []
    for _, f in cols:
        m = np.ones(len(res), bool)
        for k, v in f.items():
            m &= (res[k] == v).values
        sub.append(res[m])
    lines = [r"\begin{table}[p]\centering\footnotesize", rf"\caption{{{caption}}}", r"\begin{adjustbox}{max width=\textwidth}",
             r"\begin{threeparttable}", rf"\begin{{tabular}}{{l{'c' * len(cols)}}}", r"\toprule",
             rf"\multicolumn{{{len(cols) + 1}}}{{c}}{{{eq}}} \\", r"\midrule",
             " & " + " & ".join(h for h, _ in cols) + r" \\",
             " & " + " & ".join(f"({i + 1})" for i in range(len(cols))) + r" \\", r"\midrule"]
    for t, lab in terms:
        cs = [_cells(s[s.term == t].iloc[0], d) if (s.term == t).any() else ("", "", "") for s in sub]
        for i in range(3):
            lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + r" \\")
    lines.append(r"\midrule")
    for lab, fn in foot:
        lines.append(f"{lab} & " + " & ".join(fn(s.iloc[0]) for s in sub) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize", rf"\item \textit{{Notes:}} {notes}",
              r"\end{tablenotes}", r"\end{threeparttable}", r"\end{adjustbox}", r"\end{table}", r"\clearpage"]
    return lines


SE_NOTE = (r"OLS. Standard errors clustered by district in parentheses; wild cluster restricted bootstrap p-values (Webb "
           r"weights, 9,999 draws) in brackets; stars use the bootstrap p-values: *** $p<0.01$, ** $p<0.05$, * $p<0.1$. ")
GROUP_NOTE = (r"Industry of main work, adults 16+, Census-weighted. Tourism industries: accommodation and food (ISIC I) "
              r"plus arts and recreation (R). Other services: all other services (G--U), whoever buys them. Trade "
              r"(wholesale and retail) is part of other services. Other industry: mining, utilities, construction. ")
BAND_NOTE = (r"Each sector belongs to the catchment of the national park nearest its centroid among the parks open at the "
             r"time; bands are distance from the centroid to that park's boundary, 30 km and over omitted. ")
EQ_BAND = (r"$y^k_s = a_{p(s)} + \sum_b d^k_b\,\mathbf{1}[\mathrm{km}_s \in b] + l_1 \ln \mathrm{area}_s + "
           r"l_2 \ln \mathrm{adults}_s + e_s$")


def section_tex():
    res = pd.read_csv(RESULTS)
    f2, n0 = (lambda k: (lambda r: f"{r[k]:.2f}")), (lambda k: (lambda r: f"{int(r[k]):,}"))
    band_terms = list(zip(BTERMS, BLABS)) + [("log_area", "Log area"), ("log_adults", "Log adults 16+")]
    out = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.7in]{geometry}",
           r"\usepackage{booktabs,threeparttable,amsmath,amssymb,adjustbox}", r"\usepackage[skip=8pt]{caption}", r"\begin{document}"]
    for y in WAVES:
        cols = [(lab, {"table": "FG1", "period": y, "outcome": k}) for k, lab in GROUPS]
        cells = res[(res.table == "FG1") & (res.period == y)].iloc[0]
        nb = ", ".join(f"{lab} {int(cells[f'n_{t}'])}" for t, lab in zip(BTERMS, BLABS))
        out += _table(res, f"FG1. Workers per 100 adults by distance to the nearest park, Census {y}", EQ_BAND, cols, band_terms,
                      [("Mean of $y$", f2("mean_y")), ("Mean of $y$, 30 km and over", f2("mean_y_far")),
                       ("Share of sectors with $y=0$", f2("share_zero")), ("Sectors", n0("obs")), ("District clusters", n0("clusters")),
                       ("Catchment fixed effects", lambda r: "Yes")],
                      rf"$y^k_s$ = workers in group $k$ per 100 adults aged 16 and over in sector $s$, Census {y}; one "
                      rf"regression per column. 381 sectors outside Kigali City. Sectors per band: {nb}. " + GROUP_NOTE + BAND_NOTE +
                      (r"In 2022 farming counts as work only if mainly for the market. " if y == 2022 else "") + SE_NOTE)
    for y in WAVES:
        r1 = res[(res.table == "FG1R") & (res.period == y) & (res.term == "B0_5")]
        lines = [r"\begin{table}[p]\centering\footnotesize",
                 rf"\caption{{FG1R. Coefficient on the 0--5 km band, dropping one park catchment at a time, Census {y}}}",
                 r"\begin{adjustbox}{max width=\textwidth}", r"\begin{threeparttable}", rf"\begin{{tabular}}{{l{'c' * (len(GROUPS) + 2)}}}",
                 r"\toprule", rf"\multicolumn{{{len(GROUPS) + 3}}}{{c}}{{{EQ_BAND}}} \\", r"\midrule",
                 "Catchment dropped & " + " & ".join(lab for _, lab in GROUPS) + r" & Sectors & Sectors at 0--5 km \\", r"\midrule"]
        base = res[(res.table == "FG1") & (res.period == y) & (res.term == "B0_5")]
        blocks = [("None (Table FG1)", base, int(base.iloc[0].n_B0_5))] + \
                 [(C.PARK_LABEL[sp[5:]], r1[r1.spec == sp], int(r1[r1.spec == sp].iloc[0].n_B0_5)) for sp in sorted(r1.spec.unique())]
        for lab, b, nb5 in blocks:
            cs = [_cells(b[b.outcome == k].iloc[0], 3) for k, _ in GROUPS]
            for i in range(3):
                tail = f" & {int(b.iloc[0].obs)} & {nb5}" if i == 0 else " & & "
                lines.append(f"{lab if i == 0 else ''} & " + " & ".join(c[i] for c in cs) + tail + r" \\")
        lines += [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize",
                  r"\item \textit{Notes:} Each cell is $d^k_{0\text{--}5}$ from the regression of Table FG1 on the sample without the "
                  r"sectors of one park catchment. The other coefficients of these regressions are in "
                  r"\texttt{faber\_gaubert\_sector.csv} (table FG1R). " + GROUP_NOTE + SE_NOTE,
                  r"\end{tablenotes}", r"\end{threeparttable}", r"\end{adjustbox}", r"\end{table}", r"\clearpage"]
        out += lines
    for y in WAVES:
        cols = [(f"{lab}", {"table": "FG2", "period": y, "outcome": k, "spec": s}) for k, lab in FG2_GROUPS for s in ("1", "2")]
        terms = [("tour_p100", X_LABELS["tour_p100"]), ("log_adults", "Log adults 16+")] + [(v, X_LABELS[v]) for v in XVARS]
        r0 = res[(res.table == "FG2") & (res.period == y)].iloc[0]
        out += _table(res.assign(spec=res.spec.astype(str)), f"FG2. Co-movement of other sectors with tourism work, Census {y}",
                      r"$y^k_s = a_{d(s)} + m^k\,T_s + l_2 \ln \mathrm{adults}_s + X_s'g + e_s$", cols, terms,
                      [("Mean of $y$", f2("mean_y")), ("Sectors", n0("obs")), ("District clusters", n0("clusters")),
                       ("District fixed effects", lambda r: "Yes")],
                      rf"$y^k_s$ = workers in group $k$ per 100 adults; $T_s$ = tourism workers per 100 adults (mean "
                      rf"{r0.mean_T:.2f}, s.d.\ {r0.sd_T:.2f}); Census {y}; 381 sectors outside Kigali City. Odd columns: "
                      r"$X$ = log area. Even columns add log distance to the nearest trunk or primary road, log distance to "
                      r"Kigali, mean elevation, mean slope and mean rainfall. All $X$ are standardised. $m^k$ is a "
                      r"within-district correlation, not a causal multiplier. " + GROUP_NOTE + SE_NOTE, d=2)
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out))
    log(f"-> {TEX}")


def section_slides():
    """FG2, Census 2012, for the slides: docs/slide_tables/fg2_2012_slide (.tex and .pdf).

    Same regressions as Table FG2 (read from RESULTS, nothing re-estimated). The coefficient on tourism-industry
    work and on log adults are printed; log area and the five geography controls are shown as Yes/No rows. Their
    coefficients are in the full table.
    """
    res = pd.read_csv(RESULTS)
    res = res.assign(spec=res.spec.astype(str))
    y = 2012
    cols = [(k, sp) for k, _ in FG2_GROUPS for sp in ("1", "2")]
    sub = [res[(res.table == "FG2") & (res.period == y) & (res.outcome == k) & (res.spec == sp)] for k, sp in cols]
    n, r0 = len(cols), sub[0].iloc[0]
    cmid = "".join(rf"\cmidrule(lr){{{2 * i + 2}-{2 * i + 3}}}" for i in range(len(FG2_GROUPS)))
    lines = [r"\begin{threeparttable}", rf"\begin{{tabular}}{{l{'c' * n}}}", r"\toprule",
             rf"\multicolumn{{{n + 1}}}{{c}}{{$y^k_s = a_{{d(s)}} + m^k\,T_s + l_2 \ln \mathrm{{adults}}_s + X_s'g + e_s$}} \\",
             r"\midrule", " & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{{lab}}}" for _, lab in FG2_GROUPS) + r" \\", cmid,
             " & " + " & ".join(f"({i + 1})" for i in range(n)) + r" \\", r"\midrule"]
    cs = [_cells(s[s.term == "tour_p100"].iloc[0], 2) for s in sub]
    lines += [f"{lab} & " + " & ".join(c[i] for c in cs) + r" \\"
              for i, lab in enumerate([X_LABELS["tour_p100"] + " ($T_s$)", "", ""])]
    cs = [_cells(s[s.term == "log_adults"].iloc[0], 2) for s in sub]
    lines += [f"{lab} & " + " & ".join(c[i] for c in cs) + r" \\" for i, lab in enumerate(["Log adults 16+", ""])]
    geo = [v for v in XVARS if v != "log_area"]
    has = lambda s, vs: "Yes" if all((s.term == v).any() for v in vs) else "No"   # noqa: E731
    foot = [("Log area", lambda s: has(s, ["log_area"])), ("Geography controls", lambda s: has(s, geo)),
            ("District fixed effects", lambda s: "Yes"), ("Mean of $y$", lambda s: f"{s.iloc[0].mean_y:.2f}"),
            ("Sectors", lambda s: f"{int(s.iloc[0].obs)}"), ("District clusters", lambda s: f"{int(s.iloc[0].clusters)}")]
    lines += [r"\midrule"] + [f"{lab} & " + " & ".join(fn(s) for s in sub) + r" \\" for lab, fn in foot]
    lines += [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize",
              rf"\item \textit{{Notes:}} Census {y}. $y^k_s$: workers in group $k$ per 100 adults. $T_s$: workers in "
              rf"accommodation and food (ISIC I) or arts and recreation (R) per 100 adults (mean {r0.mean_T:.2f}, "
              rf"s.d.\ {r0.sd_T:.2f}). Other services: all other services (G--U), whoever buys them. Trade is part of "
              r"other services. Geography controls: log distance to road and to Kigali, elevation, slope, rainfall.",
              r"\end{tablenotes}", r"\end{threeparttable}"]
    f = slide_tables.standalone("fg2_2012_slide", lines)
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
