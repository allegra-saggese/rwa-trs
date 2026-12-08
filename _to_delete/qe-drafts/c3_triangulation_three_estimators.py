"""Scratch driver: the triangulation slide forest with three estimators only (Callaway-Sant'Anna, TWFE, Stacked).
Imports script4f-figures.py unchanged and calls its own functions, so the numbers and style are the script's."""
import importlib.util, sys
import pandas as pd
out = sys.argv[1]; sys.path.insert(0, ".")
spec = importlib.util.spec_from_file_location("f4", "script4f-figures.py")
f4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f4)
f4.figstyle.apply_style("slide")
f4.SLIDE_DIR = out
KEEP = [f4.CS, f4.TW, "Stacked DiD"]
rows3 = [r for r in f4.ROWS if r[0] in KEEP]
overall = pd.read_csv(f4.out_latest(f4.tables_dir, "4d-estimators", "*_overall_estimates.csv"))
agree = pd.read_csv(f4.out_latest(f4.tables_dir, "4d-estimators", "*_agreement.csv"))
print("source:", f4.out_latest(f4.tables_dir, "4d-estimators", "*_overall_estimates.csv"))
sd = f4._within_sd()
design, tag = "first expansion", "first_expansion"
o = overall[(overall.design == design) & overall.estimator.isin(KEEP)].copy()
o = o.merge(agree[agree.design == design][["outcome", "estimator", "agrees"]], on=["outcome", "estimator"], how="left")
k = o.outcome.map(sd)
o["filled"] = (o.estimator == f4.CS) | o.agrees.fillna(False).astype(bool)
colour = o.estimator.map({n: f4._hex(c) for n, _, c in rows3})
marker = o.estimator.map(lambda e: "D" if e == f4.CS else ("s" if e == f4.TW else "o"))
bands = {x: (g.ci_lo.iloc[0] / sd[x], g.ci_hi.iloc[0] / sd[x]) for x, g in o[o.estimator == f4.CS].groupby("outcome")}
t = f4._tidy(o.outcome, o.estimator, o.est / k, o.ci_lo / k, o.ci_hi / k, colour, marker, filled=o.filled)
f4.slide_forest(t, f4.SLIDE_GROUPS["main"], [n for n, _, _ in rows3], {n: lab for n, lab, _ in rows3}, "Effect (within-county SD)",
                f"forest_triangulation3_{tag}", "main", bands=bands, key=[(lab, f4._hex(c), "D" if n == f4.CS else ("s" if n == f4.TW else "o")) for n, lab, c in rows3], label_rows=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
o["est_sd"], o["lo_sd"], o["hi_sd"] = o.est / k, o.ci_lo / k, o.ci_hi / k
print(o[o.outcome.isin(f4.SLIDE_GROUPS["main"])].drop(columns=["design"]).round(4).to_string(index=False))
