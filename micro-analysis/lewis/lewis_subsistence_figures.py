"""
lewis_subsistence_figures.py -- simple descriptive figures of subsistence (own-farm-only) farm households,
EICV5 (2016/17) and EICV4 (2013/14).

Every group is a FARM household: it cultivated land and reports a positive harvest. The groups differ only in
whether any member also works off the household's own farm. Groups (farm households outside Kigali City with a positive harvest; as lewis_surplus_labour.py):
  Own farm only        no member has any job off the household's own farm (the "subsistence" sample, SUBS)
  Farm + farm wage     some member works off the own farm, but only in farm wage work (no non-farm job)
  Any non-farm job     some member has a non-farm job

Figures (output/figures/lewis/, PNG and PDF; F1-F5 and F7 one file per round, suffix _EICV5 / _EICV4;
F6 and F8 one file with a panel per round):
  F1  household profile by group: head age, members 16-64, members 65+, cultivated land (bar chart of means)
  F2  cultivated land, ares (histogram, log scale), own farm only vs other farm households
  F3  family farm days per member aged 16-64 per year (histogram)
  F4  main crop by group (share of households; stacked bar)
  F5  share of harvest value sold (bar chart by bin and group)
  F6  ln harvest value vs ln family farm days, own farm only, coloured by main crop (scatter; pooled OLS fit, no
      controls; descriptive, not the 2SLS)
  F7  household farm MPL per day, own farm only, against the median farm wage (histogram)

Inputs: extracts written by lewis_surplus_labour.py (households) and lewis_wage_gap.py (family days, crop mix,
wage jobs). Run those first.
  F6b one file per round, one panel per main crop: ln harvest value vs ln family days, own farm only; that crop's
      households in colour over all own-farm-only households in grey, with the crop's own OLS slope (no controls)
  P0  profile table by group and round -> micro-analysis/latex/lewis_subsistence_profile.tex and micro-analysis/latex/lewis_subsistence_profile.csv
  F9  harvest value in RWF (levels) vs ln family farm days, own farm only (scatter with a level-log OLS fit, no
      controls; slope = RWF per log point of days; y-axis shown up to the 99th percentile, all points in the fit)
  F8  harvest value (RWF) vs cultivated land (ares), all farm households, female vs male head (log-log scatter with
      an OLS fit per group; no controls) MPL in F7 uses the W1 2SLS elasticity (own farm only, days) from lewis_wage_gap.csv.
  F10 family farm days and hours per year by main crop: own farm only vs all farm households (bar chart of means)
  F11 share of households with a member in wage work (farm wage, non-farm wage, either) by decile of family farm
      days (hours) per member aged 16-64, all farm households (binned means)
  F12 share of harvest value sold by main crop and group (bar chart of means)
  F13 large crops: household's self-reported harvest value vs kg harvested x median sale price per kg of that crop
      in the district (crop national median where the district has fewer than 10 sellers), log-log with 45-degree line
  F14 consumption vs harvest value, all farm households: (a) total consumption, (b) own-produced food consumed;
      log-log, 45-degree line, OLS fit per group (no controls)

AER layout: each figure is also written as its own LaTeX page, figure on top and caption and notes below
(micro-analysis/latex/figures/lewis_subsistence/<name>.tex and .pdf). The plot carries no title; the caption holds it.
P0 is reported as means with standard deviations in parentheses (AER layout).
"""
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]  # repository root
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "helpers")); sys.path.insert(0, str(ROOT / "micro-analysis"))
import paths as P  # noqa: E402
import lewis_surplus_labour as S  # noqa: E402
import lewis_wage_gap as W  # noqa: E402

RND = "EICV5"
OUT = P.FIGS / "lewis"                              # PNG/PDF for coauthors (Dropbox)
AER = P.REPO_LATEX_FIGS / "lewis_subsistence"  # AER pages, versioned in the repo
GROUPS = ["Own farm only", "Farm + farm wage", "Any non-farm job"]
COL = {"Own farm only": "#1b4f72", "Farm + farm wage": "#7fb3d5", "Any non-farm job": "#bfbfbf"}
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False})


def data():
    d = (pd.read_parquet(S.EXTRACT).merge(pd.read_parquet(W.FAM_X), on=["hhid", "round"], how="left")
         .merge(pd.read_parquet(W.CROP_X), on=["hhid", "round"], how="left"))
    d = d.copy()
    d["group"] = np.select([d.any_off == 0, d.any_nonfarm == 0], GROUPS[:2], GROUPS[2])
    d["days_pw"] = d.D_fam / d.n_1664.where(d.n_1664 > 0)
    return d


NOTES = {}   # figure name -> notes paragraph for the AER page (method, sample, N)
GROUP_NOTE = ("Farm households outside Kigali City that cultivated land and report a positive harvest value. Own farm "
              "only: no member works off the household's own farm. Farm + farm wage: some member does farm wage work, "
              "none has a non-farm job. Any non-farm job: some member has a non-farm job.")
AER_STEMS = []


def save(fig, name, suffix=None, caption=None):
    """Save PNG/PDF without a plot title, plus an AER page (figure, caption below, notes) in micro-analysis/latex/figures/lewis_subsistence/."""
    suffix = f"_{RND}" if suffix is None else suffix
    OUT.mkdir(parents=True, exist_ok=True); AER.mkdir(parents=True, exist_ok=True)
    cap = caption or (fig._suptitle.get_text() if fig._suptitle else "")
    if fig._suptitle:
        fig._suptitle.set_text("")
    if len(fig.axes) == 1:
        cap = cap or fig.axes[0].get_title(); fig.axes[0].set_title("")
    fig.tight_layout()
    stem = f"{name}{suffix}"
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=200)
    fig.savefig(AER / f"{stem}_plot.pdf")
    plt.close(fig)
    esc = lambda t: t.replace("%", r"\%").replace("&", r"\&").replace("_", r"\_")
    tex = [r"\documentclass[11pt]{article}", r"\usepackage[margin=0.8in]{geometry}",
           r"\usepackage[T1]{fontenc}", r"\usepackage{graphicx,caption,helvet}", r"\renewcommand{\familydefault}{\sfdefault}",
           r"\captionsetup{font=small,labelfont=bf}", r"\pagestyle{empty}", r"\begin{document}",
           r"\begin{figure}[h]\centering", rf"\includegraphics[width=\textwidth]{{{stem}_plot.pdf}}",
           rf"\caption{{{esc(cap)}}}",
           r"\begin{minipage}{\textwidth}\footnotesize\textit{Notes:} " + esc(NOTES.get(name, GROUP_NOTE)) +
           rf" Data: EICV, NISR. Script: micro-analysis/lewis\_subsistence\_figures.py ({esc(stem)}).\end{{minipage}}",
           r"\end{figure}", r"\end{document}"]
    (AER / f"{stem}.tex").write_text("\n".join(tex) + "\n")
    AER_STEMS.append(stem)
    print(f"-> {OUT / stem}.png")


def compile_aer():
    import subprocess
    for st in AER_STEMS:
        subprocess.run(["pdflatex", "-interaction=nonstopmode", f"{st}.tex"], cwd=AER,
                       stdout=subprocess.DEVNULL, check=False)
        for ext in ("aux", "log"):
            (AER / f"{st}.{ext}").unlink(missing_ok=True)
    print(f"-> {AER} ({len(AER_STEMS)} AER pages)")


def f1(d):
    vars_ = [("head_age", "Head age (years)"), ("n_1664", "Members aged 16-64"), ("n_65p", "Members aged 65+"),
             ("Land", "Cultivated land (ares)")]
    fig, ax = plt.subplots(1, 4, figsize=(11, 3.2))
    for a, (v, lab) in zip(ax, vars_):
        m = d.groupby("group")[v].mean().reindex(GROUPS)
        a.bar(range(3), m.values, color=[COL[g] for g in GROUPS])
        for i, x in enumerate(m.values):
            a.text(i, x, f"{x:.1f}", ha="center", va="bottom", fontsize=8)
        a.set_xticks(range(3), ["Own farm\nonly", "Farm +\nfarm wage", "Any\nnon-farm"], fontsize=8)
        a.set_title(lab, fontsize=10)
    n = d.group.value_counts().reindex(GROUPS)
    fig.suptitle(f"Farm households by type of work, {RND} (means; N = " +
                 ", ".join(f"{int(x):,}" for x in n) + ")", fontsize=10)
    save(fig, "F1_profile")


def _hist2(d, v, bins, xlabel, name, logx=False, title=""):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    sub, oth = d[d.group == GROUPS[0]][v].dropna(), d[d.group != GROUPS[0]][v].dropna()
    for x, lab, c in [(oth, "Other farm households", "#bfbfbf"), (sub, "Own farm only", COL[GROUPS[0]])]:
        ax.hist(x, bins=bins, density=True, alpha=0.75 if c != "#bfbfbf" else 1, color=c,
                label=f"{lab} (median {x.median():.0f}, N = {len(x):,})")
    if logx:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel); ax.set_ylabel("Density"); ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.02)); ax.set_title(title, fontsize=10, pad=34)
    save(fig, name)


def f4(d):
    order = ["pulse", "sweetpot", "banana", "cereal", "cassava", "potato", "coffee", "other"]
    sh = pd.crosstab(d.group, d.main_crop, normalize="index").reindex(index=GROUPS, columns=order).fillna(0) * 100
    fig, ax = plt.subplots(figsize=(7, 3.6))
    cmap = plt.get_cmap("cividis", len(order)); left = np.zeros(3)
    for i, c in enumerate(order):
        ax.barh(range(3), sh[c], left=left, color=cmap(i), label=W.CROP_LAB[c].split(" (")[0])
        left += sh[c].values
    ax.set_yticks(range(3), GROUPS); ax.invert_yaxis(); ax.set_xlabel("% of households")
    ax.legend(frameon=False, fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    ax.set_title(f"Main crop (largest share of harvest value), {RND}", fontsize=10)
    save(fig, "F4_main_crop")


def f5(d):
    bins = [-0.01, 0, 0.25, 0.5, 1.0]; labs = ["None", "1-25%", "25-50%", "Over 50%"]
    d = d.assign(b=pd.cut(d.mkt_share, bins, labels=labs))
    sh = pd.crosstab(d.group, d.b, normalize="index").reindex(GROUPS) * 100
    fig, ax = plt.subplots(figsize=(6.5, 3.6)); w = 0.27
    for i, g in enumerate(GROUPS):
        ax.bar(np.arange(4) + (i - 1) * w, sh.loc[g], w, color=COL[g], label=g)
    ax.set_xticks(range(4), labs); ax.set_xlabel("Share of harvest value sold"); ax.set_ylabel("% of households")
    ax.legend(frameon=False, fontsize=8); ax.set_title(f"How much of the harvest is sold, {RND}", fontsize=10)
    save(fig, "F5_marketed_share")


CROP_ORDER = ["pulse", "sweetpot", "banana", "cereal", "cassava", "potato", "coffee", "other"]
CROP_COL = dict(zip(CROP_ORDER, ["#1b4f72", "#e69f00", "#009e73", "#cc79a7", "#56b4e9", "#d55e00", "#7f4f24",
                                 "#bfbfbf"]))


def _rounds(ax_row, d, fn):
    for ax, rn in zip(ax_row, ["EICV5", "EICV4"]):
        fn(ax, d[d["round"] == rn], rn)


def f6(d):
    def panel(ax, x, rn):
        x = x[(x.group == GROUPS[0]) & (x.D_fam > 0)].dropna(subset=["main_crop"])
        lx, ly = np.log(x.D_fam), np.log(x.Q)
        for c in CROP_ORDER:
            m = x.main_crop == c
            if m.any():
                ax.scatter(lx[m], ly[m], s=8, alpha=0.6, color=CROP_COL[c], edgecolor="none",
                           label=f"{W.CROP_LAB[c].split(' (')[0]} ({int(m.sum())})")
        b = np.polyfit(lx, ly, 1); g = np.linspace(lx.min(), lx.max(), 50)
        ax.plot(g, np.polyval(b, g), color="black", lw=1.2)
        ax.set_title(f"{S.ROUNDS[rn]['label']}: OLS slope {b[0]:.2f}, N = {len(x):,}", fontsize=10)
        ax.set_xlabel("ln family farm days per year"); ax.set_ylabel("ln harvest value (RWF)")
        ax.legend(frameon=False, fontsize=7, title="Main crop (households)", title_fontsize=7, loc="lower right")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    _rounds(ax, d, panel)
    fig.suptitle("Output and family labour, own-farm-only households, by main crop (OLS, no controls)", fontsize=10)
    save(fig, "F6_output_vs_days_by_crop", "")


def f6b(d):
    for rn in ["EICV5", "EICV4"]:
        x = d[(d["round"] == rn) & (d.group == GROUPS[0]) & (d.D_fam > 0)].dropna(subset=["main_crop"])
        lx, ly = np.log(x.D_fam), np.log(x.Q)
        fig, axs = plt.subplots(2, 4, figsize=(12, 6), sharex=True, sharey=True)
        for ax, c in zip(axs.flat, CROP_ORDER):
            m = (x.main_crop == c).values
            ax.scatter(lx[~m], ly[~m], s=3, color="#e0e0e0", edgecolor="none")
            col = CROP_COL[c] if c != "other" else "#555555"
            ax.scatter(lx[m], ly[m], s=7, alpha=0.7, color=col, edgecolor="none")
            t = W.CROP_LAB[c].split(" (")[0].replace("Maize, sorghum and other cereals", "Cereals")
            if m.sum() >= 10:
                b = np.polyfit(lx[m], ly[m], 1); g = np.linspace(lx[m].min(), lx[m].max(), 20)
                ax.plot(g, np.polyval(b, g), color="black", lw=1.1)
                t += f"\nN = {int(m.sum())}, slope {b[0]:.2f}"
            else:
                t += f"\nN = {int(m.sum())}"
            ax.set_title(t, fontsize=9)
        for ax in axs[1]:
            ax.set_xlabel("ln family farm days")
        for ax in axs[:, 0]:
            ax.set_ylabel("ln harvest value (RWF)")
        fig.suptitle(f"Output and family labour by main crop, own-farm-only households, {S.ROUNDS[rn]['label']} "
                     f"(OLS within crop, no controls; grey = all other own-farm-only households)", fontsize=10)
        save(fig, "F6b_output_vs_days_crop_panels", f"_{rn}")


PROFILE = [  # (column, label, decimals)
    ("n_members", "Household members", 1), ("n_1664", "Members aged 16--64", 1), ("n_0_15", "Members aged 0--15", 1),
    ("n_65p", "Members aged 65+", 2), ("mean_age", "Mean age of members (years)", 1),
    ("head_age", "Head age (years)", 1), ("head_female", r"Female head (\%)", 1),
    ("head_school", "Head years of schooling", 1), ("adult_school", "Mean schooling, members 16--64 (years)", 1),
    ("any_absent", r"Any member away $\geq$1 month in last 12 months (\%)", 1),
    ("any_absent_work", r"Any member away $\geq$1 month for work (\%)", 1),
    ("Land", "Cultivated land (ares)", 1), ("Q", "Harvest value (RWF '000 per year)", 0),
    ("mkt_share", r"Share of harvest value sold (\%)", 1),
    ("main_share", r"Main crop's share of harvest value (\%)", 1)]


def profile(d):
    """Means by group and round; persons file gives mean age and absence (migration) for all members."""
    ext = []
    for rn in ["EICV5", "EICV4"]:
        p = S.persons(rn)
        p["away"] = p.s1q7.eq(1).astype(float)
        ext.append(p.groupby("hhid").agg(mean_age=("age", "mean"), any_absent=("away", "max"),
                                          any_absent_work=("absent_work", "max")).reset_index().assign(round=rn))
    d = d.merge(pd.concat(ext), on=["hhid", "round"], how="left")
    for c in ["head_female", "any_absent", "any_absent_work", "mkt_share", "main_share"]:
        d[c] = 100 * d[c]
    d["Q"] = d.Q / 1000
    rows = []
    for rn in ["EICV5", "EICV4"]:
        for g in GROUPS + ["All farm households"]:
            x = d[d["round"] == rn] if g.startswith("All") else d[(d["round"] == rn) & (d.group == g)]
            r = {"round": rn, "group": g, "N": len(x), **{c: x[c].mean() for c, _, _ in PROFILE},
                 **{f"{c}_sd": x[c].std() for c, _, _ in PROFILE}}
            r.update({f"main_{c}": 100 * (x.main_crop == c).mean() for c in CROP_ORDER})
            rows.append(r)
    t = pd.DataFrame(rows)
    out = P.REPO_LATEX / "lewis_subsistence_profile.csv"
    t.to_csv(out, index=False); print(f"-> {out}")
    cols = [(rn, g) for rn in ["EICV5", "EICV4"] for g in GROUPS + ["All farm households"]]
    cell = lambda rn, g, c, k: f"{t[(t['round'] == rn) & (t.group == g)][c].iloc[0]:,.{k}f}"
    body = []
    for c, lab, k in PROFILE:
        body.append(f"{lab} & " + " & ".join(cell(rn, g, c, k) for rn, g in cols) + r" \\")
        body.append(" & " + " & ".join(f"({cell(rn, g, c + '_sd', k)})" for rn, g in cols) + r" \\")
    body += [r"\midrule", r"\multicolumn{9}{l}{\textit{Main crop (\% of households)}} \\"]
    body += [rf"\quad {W.CROP_LAB[c].split(' (')[0]} & " + " & ".join(cell(rn, g, f"main_{c}", 1) for rn, g in cols)
             + r" \\" for c in CROP_ORDER]
    allN = lambda rn: t[(t['round'] == rn) & (t.group == 'All farm households')].N.iloc[0]
    body += [r"\midrule", "Households & " + " & ".join(cell(rn, g, "N", 0) for rn, g in cols) + r" \\",
             r"Share of farm households (\%) & " + " & ".join(
                 f"{100 * t[(t['round'] == rn) & (t.group == g)].N.iloc[0] / allN(rn):.1f}" for rn, g in cols) + r" \\",
             rf"\multicolumn{{9}}{{l}}{{Total farm households, both rounds: {int(allN('EICV5') + allN('EICV4')):,}}} \\"]
    head = [r" & \multicolumn{4}{c}{EICV5 (2016/17)} & \multicolumn{4}{c}{EICV4 (2013/14)} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            " & " + " & ".join(["Own farm only", "Farm + farm wage", "Any non-farm", "All"] * 2) + r" \\"]
    tex = ([r"\documentclass[11pt]{article}", r"\usepackage[margin=0.6in,landscape]{geometry}",
            r"\usepackage{booktabs,threeparttable}", r"\begin{document}"] +
           S._wrap("Farm Households by Type of Work: Summary Statistics (P0)",
                   "Means, standard deviations in parentheses", 8, head, body,
                   r"Farm households outside Kigali City that cultivated land and report a positive harvest value. "
                   r"Own farm only: no member works off the household's own farm. Farm + farm wage: some member does "
                   r"farm wage work, none has a non-farm job. Any non-farm: some member has a non-farm job. Mean age "
                   r"and absence use all household members. Away: member absent from the household at least one month "
                   r"in the last 12 months (for work: reason seasonal work or working away). Harvest value in nominal "
                   r"RWF of each survey. Main crop: crop group with the largest share of harvest value. "
                   r"Household-level variables, unweighted; a few are missing for some households (no unique head, "
                   r"no members 16--64), so cell counts can fall slightly below the household count.")
           + [r"\end{document}"])
    (P.REPO_LATEX / "lewis_subsistence_profile.tex").write_text("\n".join(tex) + "\n")
    print(t.set_index(["round", "group"]).T.round(1).to_string())


def f9(d):
    def panel(ax, x, rn):
        x = x[(x.group == GROUPS[0]) & (x.D_fam > 0)]
        lx, y = np.log(x.D_fam), x.Q
        b = np.polyfit(lx, y, 1); g = np.linspace(lx.min(), lx.max(), 50)
        ax.scatter(lx, y, s=6, alpha=0.4, color=COL[GROUPS[0]], edgecolor="none")
        ax.plot(g, np.polyval(b, g), color="black", lw=1.2)
        ax.set_ylim(0, y.quantile(0.99))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:,.0f}k"))
        ax.set_title(f"{S.ROUNDS[rn]['label']}: slope {b[0]:,.0f} RWF per log point, N = {len(x):,}", fontsize=10)
        ax.set_xlabel("ln family farm days per year"); ax.set_ylabel("Harvest value, RWF per year")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    _rounds(ax, d, panel)
    fig.suptitle("Output (RWF) and family labour, own-farm-only households (level-log OLS, no controls; "
                 "y-axis cut at the 99th percentile)", fontsize=10)
    save(fig, "F9_output_level_vs_lndays", "")


def f8(d):
    hc = {0: ("Male head", "#7fb3d5"), 1: ("Female head", "#c0392b")}
    def panel(ax, x, rn):
        x = x.dropna(subset=["head_female"])
        for f in (0, 1):
            y = x[x.head_female == f]; lab, c = hc[f]
            lx, ly = np.log(y.Land), np.log(y.Q); b = np.polyfit(lx, ly, 1)
            ax.scatter(y.Land, y.Q, s=4, alpha=0.25, color=c, edgecolor="none")
            g = np.linspace(lx.min(), lx.max(), 50)
            ax.plot(np.exp(g), np.exp(np.polyval(b, g)), color=c, lw=1.8,
                    label=f"{lab}: N = {len(y):,}, median output {y.Q.median():,.0f} RWF, slope {b[0]:.2f}")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlabel("Cultivated land, ares (log scale)"); ax.set_ylabel("Harvest value, RWF per year (log scale)")
        ax.set_title(S.ROUNDS[rn]["label"], fontsize=10); ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    _rounds(ax, d, panel)
    fig.suptitle("Farm output and land, by sex of household head, all farm households (OLS fit per group, no controls)",
                 fontsize=10)
    save(fig, "F8_output_vs_land_by_head_sex", "")


def f7(d):
    res = pd.read_csv(W.RESULTS)
    a = res[(res.table == "W1") & (res["round"] == RND) & (res["sample"] == "SUBS") & (res.term == "ln_D")].coef.iloc[0]
    w = res[(res.table == "W2") & (res["round"] == RND) & (res["sample"] == "AG") & (res.outcome == "wage_day")].coef.iloc[0]
    x = d[(d.group == GROUPS[0]) & (d.D_fam > 0)]
    mpl = (a * x.Q / x.D_fam).clip(upper=3000)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.hist(mpl, bins=np.arange(0, 3050, 100), color=COL[GROUPS[0]])
    ax.axvline(w, color="black", ls="--", lw=1.2)
    ax.text(w + 40, ax.get_ylim()[1] * 0.9, f"Median farm wage\n{w:,.0f} RWF/day", fontsize=8)
    ax.set_xlabel(f"Farm MPL, RWF per family day (= {a:.2f} x output per day; top-coded at 3,000)")
    ax.set_ylabel("Households")
    ax.set_title(f"Farm MPL below the farm wage: {100 * (mpl < w).mean():.0f}% of own-farm-only households, "
                 f"{RND}", fontsize=9)
    save(fig, "F7_mpl_vs_wage")


def _short(c):
    return (W.CROP_LAB[c].split(" (")[0].replace("Maize, sorghum and other cereals", "Cereals")
            .replace("Beans and other pulses", "Pulses"))


def _wage_flags():
    out = []
    for rn in ["EICV5", "EICV4"]:
        j = S.jobs(rn)
        f = j.assign(fw=j.s6bq15.eq(1), nw=j.s6bq15.eq(2)).groupby("hhid")[["fw", "nw"]].max().reset_index()
        out.append(f.assign(round=rn))
    w = pd.concat(out)
    w["any_w"] = w.fw | w.nw
    return w


def f10(d):
    NOTES["F10_labour_by_crop"] = (GROUP_NOTE + " Days (hours): sum over members' own-farm jobs of months x 4.33 x days "
                                   "(hours) per week; per week from the last 7 days, or the round median for jobs not "
                                   "worked that week. Main crop: crop group with the largest share of harvest value. "
                                   "Bars are household means.")
    for rn in ["EICV5", "EICV4"]:
        x = d[d["round"] == rn].dropna(subset=["main_crop"])
        fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
        for ax, v, lab in [(axs[0], "D_fam", "Family farm days per year"), (axs[1], "H_fam", "Family farm hours per year")]:
            w = 0.38
            for i, (smp, col, nm) in enumerate([(x[x.group == GROUPS[0]], COL[GROUPS[0]], "Own farm only"),
                                                 (x, "#bfbfbf", "All farm households")]):
                m = smp.groupby("main_crop")[v].mean().reindex(CROP_ORDER)
                ax.bar(np.arange(8) + (i - 0.5) * w, m.values, w, color=col, label=nm)
            ax.set_xticks(range(8), [_short(c) for c in CROP_ORDER], rotation=30, ha="right", fontsize=8)
            ax.set_ylabel(lab + " (mean per household)", fontsize=9); ax.legend(frameon=False, fontsize=8)
        fig.suptitle(f"Family farm labour by main crop, {S.ROUNDS[rn]['label']}")
        save(fig, "F10_labour_by_crop", f"_{rn}")


def f11(d, wf):
    NOTES["F11_wage_work_vs_farm_labour"] = (
        "All farm households outside Kigali City (cultivated land, positive harvest). Households sorted into deciles "
        "of family farm days (hours) per member aged 16-64; each point is the decile mean of the x variable and the "
        "share of households in which at least one member holds a wage job in the last 12 months: farm wage (status "
        "wage farm) or non-farm wage (status wage non-farm). Not adjusted for household size or land.")
    d = d.merge(wf, on=["hhid", "round"], how="left")
    for c in ["fw", "nw", "any_w"]:
        d[c] = 100 * d[c].fillna(False).astype(float)
    d["hours_pw"] = d.H_fam / d.n_1664.where(d.n_1664 > 0)
    fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharey=True)
    for i, rn in enumerate(["EICV5", "EICV4"]):
        x = d[d["round"] == rn]
        for j, (v, lab) in enumerate([("days_pw", "Family farm days per year, per member aged 16-64"),
                                      ("hours_pw", "Family farm hours per year, per member aged 16-64")]):
            y = x.dropna(subset=[v]).copy(); y["bin"] = pd.qcut(y[v], 10, labels=False, duplicates="drop")
            b = y.groupby("bin").agg(xm=(v, "mean"), any_w=("any_w", "mean"), fw=("fw", "mean"), nw=("nw", "mean"))
            ax = axs[i, j]
            ax.plot(b.xm, b.any_w, "o-", color="black", label="Any wage work")
            ax.plot(b.xm, b.fw, "s--", color=COL[GROUPS[1]], label="Farm wage work")
            ax.plot(b.xm, b.nw, "^:", color="#c0392b", label="Non-farm wage work")
            ax.set_xlabel(lab, fontsize=9); ax.set_title(f"{S.ROUNDS[rn]['label']} (N = {len(y):,})", fontsize=9)
            if j == 0:
                ax.set_ylabel("% of households with a member in")
            ax.legend(frameon=False, fontsize=7)
    fig.suptitle("Own-farm work and wage work outside the household, all farm households (decile means)")
    save(fig, "F11_wage_work_vs_farm_labour", "")


def f12(d):
    NOTES["F12_share_sold_by_crop"] = (GROUP_NOTE + " Share sold: value of crops sold over the household's harvest "
                                       "value (large crops: kg sold x price; small crops: amount received, annualised), "
                                       "capped at 1. Bars are household means by main crop.")
    for rn in ["EICV5", "EICV4"]:
        x = d[d["round"] == rn].dropna(subset=["main_crop"])
        fig, ax = plt.subplots(figsize=(8, 3.8)); w = 0.27
        for i, g in enumerate(GROUPS):
            m = 100 * x[x.group == g].groupby("main_crop").mkt_share.mean().reindex(CROP_ORDER)
            ax.bar(np.arange(8) + (i - 1) * w, m.values, w, color=COL[g], label=g)
        ax.set_xticks(range(8), [_short(c) for c in CROP_ORDER], rotation=30, ha="right")
        ax.set_ylabel("Share of harvest value sold (%, mean)"); ax.legend(frameon=False, fontsize=8)
        ax.set_title(f"Share of the harvest sold, by main crop and type of household, {S.ROUNDS[rn]['label']}")
        save(fig, "F12_share_sold_by_crop", f"_{rn}")


def f13(d):
    NOTES["F13_value_check"] = (
        "All farm households outside Kigali City with a positive large-crop harvest (cereals, pulses, Irish potato, "
        "coffee and other crops in EICV module s7d). y: household's own reported value of the entire harvest, summed "
        "over large crops. x: kg harvested x the median sale price per kg of that crop among sellers in the "
        "household's district (the crop's national median where the district has fewer than 10 sellers), summed over "
        "large crops. Ratio = y / x. Small crops (banana, cassava, sweet potato, vegetables) have no quantity-price check.")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, rn in zip(axs, ["EICV5", "EICV4"]):
        r = S.ROUNDS[rn]
        L = S._read(rn, "large", ["hhid", r["l_val"]])
        sr = L.assign(v=S._num(L[r["l_val"]])).groupby("hhid").v.sum(min_count=1).rename("Q_large_self").reset_index()
        x = d[d["round"] == rn].merge(sr, on="hhid", how="left")
        x = x[(x.Q_large_self > 0) & (x.Q_large > 0)]
        lx, ly = np.log(x.Q_large), np.log(x.Q_large_self)
        ax.scatter(x.Q_large, x.Q_large_self, s=4, alpha=0.25, color=COL[GROUPS[0]], edgecolor="none")
        lo, hi = np.exp(min(lx.min(), ly.min())), np.exp(max(lx.max(), ly.max()))
        ax.plot([lo, hi], [lo, hi], color="black", lw=1, ls="--", label="45-degree line")
        ratio = x.Q_large_self / x.Q_large
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlabel("kg harvested x district median sale price (RWF, log scale)")
        ax.set_ylabel("Self-reported harvest value (RWF, log scale)")
        ax.set_title(f"{S.ROUNDS[rn]['label']}: N = {len(x):,}, corr(log) = {np.corrcoef(lx, ly)[0, 1]:.2f}, "
                     f"median ratio {ratio.median():.2f}", fontsize=9)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
        print(f"F13 {rn}: N={len(x)} corr={np.corrcoef(lx, ly)[0, 1]:.3f} median ratio={ratio.median():.3f} "
              f"p25={ratio.quantile(.25):.2f} p75={ratio.quantile(.75):.2f}")
    fig.suptitle("Self-reported harvest value vs quantity at district median prices, large crops, all farm households")
    save(fig, "F13_value_check", "")


def f14(d):
    NOTES["F14_consumption_vs_harvest"] = (
        GROUP_NOTE + " Consumption from the NISR poverty file: total consumption (cons1) and the value of own-produced "
        "food consumed (exp16_2), RWF per year, nominal. Harvest value: household's reported value of the entire crop "
        "harvest (livestock excluded). Lines: OLS of log consumption on log harvest value per group, no controls. "
        "Median ratio: consumption / harvest value.")
    for rn in ["EICV5", "EICV4"]:
        x = d[(d["round"] == rn) & (d.C > 0) & (d.Q > 0)]
        fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))
        for ax, v, lab in [(axs[0], "C", "Total household consumption (RWF per year, log scale)"),
                           (axs[1], "C_own", "Own-produced food consumed (RWF per year, log scale)")]:
            for g in GROUPS:
                y = x[(x.group == g) & (x[v] > 0)]
                ax.scatter(y.Q, y[v], s=3, alpha=0.2, color=COL[g], edgecolor="none")
                b = np.polyfit(np.log(y.Q), np.log(y[v]), 1); gg = np.linspace(np.log(y.Q).min(), np.log(y.Q).max(), 30)
                ax.plot(np.exp(gg), np.exp(np.polyval(b, gg)), color=COL[g] if g != GROUPS[2] else "#555555", lw=2,
                        label=f"{g}: slope {b[0]:.2f}, median ratio {(y[v] / y.Q).median():.2f}")
                print(f"F14 {rn} {v} {g}: slope={b[0]:.3f} median ratio={(y[v] / y.Q).median():.3f} n={len(y)}")
            lo, hi = x.Q.quantile(.001), x.Q.max()
            ax.plot([lo, hi], [lo, hi], color="black", lw=1, ls="--", label="45-degree line")
            ax.set_xscale("log"); ax.set_yscale("log")
            ax.set_xlabel("Harvest value (RWF per year, log scale)"); ax.set_ylabel(lab, fontsize=9)
            ax.legend(frameon=False, fontsize=7, loc="upper left")
        fig.suptitle(f"Consumption and harvest value by type of household, {S.ROUNDS[rn]['label']}")
        save(fig, "F14_consumption_vs_harvest", f"_{rn}")


def main():
    global RND
    d_all = data()
    f6(d_all); f6b(d_all); f8(d_all); f9(d_all); profile(d_all)
    f10(d_all); f11(d_all, _wage_flags()); f12(d_all); f13(d_all); f14(d_all)
    for RND in ["EICV5", "EICV4"]:
        _one(d_all[d_all["round"] == RND])
    compile_aer()


def _one(d):
    f1(d)
    _hist2(d, "Land", np.logspace(0, np.log10(1000), 40), "Cultivated land, ares (log scale)", "F2_land", logx=True,
           title=f"Cultivated land, {RND}")
    _hist2(d, "days_pw", np.arange(0, 420, 15), "Family farm days per year, per member aged 16-64",
           "F3_days_per_worker", title=f"Own-farm work per working-age member, {RND}")
    f4(d); f5(d); f7(d)


if __name__ == "__main__":
    main()
