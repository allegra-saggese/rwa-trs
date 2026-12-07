"""Lewis (1954) analysis: surplus labour on subsistence farms, the farm-MPL vs wage gap, and whether labour supply
to the modern (services) sector is elastic, in EICV, the LFS, the Census and the published SAS series.

Run every section in order:   python micro-analysis/lewis.py
Run some sections:            python micro-analysis/lewis.py --only <name> [<name> ...]
List the sections:            python micro-analysis/lewis.py --list

Each section runs one module of micro-analysis/lewis/, exactly as `python <module>.py` would (all of that module's
own sections, in order). To run one section of a module, call the module directly, e.g.
`python micro-analysis/lewis/lewis_wage_gap.py --only reg`.

Sections, in run order (claim A: farm MPL ~ 0; B: modern wage > farm wage; C: elastic labour supply):
  surplus_labour   lewis/lewis_surplus_labour.py      A   EICV household extract, production function, off-farm work
  wage_gap         lewis/lewis_wage_gap.py            A,B farm MPL vs farm and non-farm wages (uses surplus_labour)
  figures          lewis/lewis_subsistence_figures.py     descriptive figures of subsistence households (uses both above)
  ag_output        lewis/ag_output_trend.py           A   national crop output vs the share of adults who farm (SAS)
  labour_supply    lewis/lewis_labour_supply.py       C   district employment and wages against park tourism (LFS)
  lfs_subsistence  lewis/lewis_lfs_subsistence.py         services workers vs subsistence producers, person level (LFS)
  census_cross     lewis/lewis_census_cross.py        C   services premium over farm work across sectors (Census)

Writes extracts to data/harmonized/extracts/ (eicv_, lfs_, census_lewis_*), coefficients to
output/tables/regressions/lewis_*.csv, and AER tables, figure pages and slide tables to micro-analysis/latex/.
Notes on each module: docs/lewis_*.md and docs/ag_output_trend.md.
"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "lewis"
sys.path.insert(0, str(HERE))

SECTIONS = {
    "surplus_labour": "lewis_surplus_labour",
    "wage_gap": "lewis_wage_gap",
    "figures": "lewis_subsistence_figures",
    "ag_output": "ag_output_trend",
    "labour_supply": "lewis_labour_supply",
    "lfs_subsistence": "lewis_lfs_subsistence",
    "census_cross": "lewis_census_cross",
}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="+", choices=list(SECTIONS), help="run only these sections, in run order")
    ap.add_argument("--list", action="store_true", help="list the sections and exit")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(SECTIONS)); return 0
    for name, module in SECTIONS.items():
        if a.only and name not in a.only:
            continue
        print(f"\n==== {name}  ({module}.py)", flush=True)
        path = HERE / f"{module}.py"
        saved = sys.argv[:]
        sys.argv = [str(path)]          # modules that read arguments see none, as when run on their own
        try:
            runpy.run_path(str(path), run_name="__main__")
        except SystemExit as e:         # the modules end with sys.exit(main()): stop only on a failure
            if e.code not in (None, 0):
                raise
        finally:
            sys.argv = saved
    return 0


if __name__ == "__main__":
    sys.exit(main())
