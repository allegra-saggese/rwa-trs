"""
slide_tables.py -- write one regression table as a standalone document for the presentation.

Used by the `slides` section of lewis_wage_gap.py, lewis_census_cross.py and faber_gaubert_sector.py. A table goes on
a slide as the PDF written here, so it keeps the AER layout of micro-analysis/latex/*_tables.tex and no number is typed by hand.

Run on its own (python helpers/slide_tables.py), it writes the tables of AS_IS: tables that go on a slide
exactly as they stand in micro-analysis/latex/*_tables.tex.

Output: micro-analysis/latex/slide_tables/<stem>.tex and <stem>.pdf.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths as P  # noqa: E402

SLIDES = P.REPO_SLIDES
FLOAT_LINES = (r"\begin{table}", r"\caption{", r"\end{table}", r"\clearpage")


def standalone(stem: str, table_lines: list[str], size: str = r"\scriptsize", packages: str = "",
               varwidth: bool = False) -> Path:
    """Write the table as a standalone LaTeX document and compile it.

    The standalone class crops the page to its content, so the PDF is the table and nothing else. The float wrapper
    (table environment, caption, page break) is dropped because a standalone page cannot hold a float; the slide
    title carries the caption. Without pdflatex on the machine the .tex is still written.

    packages: extra packages the table needs (comma-separated), for example "adjustbox".
    varwidth: set for a table whose notes are a separate paragraph under the tabular (the layout of
              census_park_regressions._tex_wrap), so that the notes go below the table and not beside it.
    """
    opts = "border=6pt,varwidth" if varwidth else "border=6pt"
    pk = "booktabs,threeparttable,amsmath,amssymb" + ("," + packages if packages else "")
    first = size + r"\setlength{\tabcolsep}{4pt}" + (r"\setlength{\parindent}{0pt}" if varwidth else "")
    doc = ([rf"\documentclass[{opts}]{{standalone}}", rf"\usepackage{{{pk}}}",
            r"\renewcommand{\arraystretch}{0.9}", r"\begin{document}", first]
           + [l for l in table_lines if not l.startswith(FLOAT_LINES)] + [r"\end{document}"])
    SLIDES.mkdir(exist_ok=True)
    f = SLIDES / f"{stem}.tex"
    f.write_text("\n".join(doc) + "\n")
    if shutil.which("pdflatex"):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f.name], cwd=SLIDES, check=True,
                       capture_output=True)
        for ext in (".aux", ".log"):
            (SLIDES / f"{stem}{ext}").unlink(missing_ok=True)
    return f


def full_table(tex: Path, caption: str) -> list[str]:
    """The lines of one table of a micro-analysis/latex/*_tables.tex file, found by its caption (exactly one match required)."""
    blocks = [b for b in tex.read_text().split(r"\begin{table}")[1:] if rf"\caption{{{caption}}}" in b]
    if len(blocks) != 1:
        raise ValueError(f"{len(blocks)} tables with caption {caption!r} in {tex.name}; build that file first")
    return (r"\begin{table}" + blocks[0].split(r"\end{table}")[0] + r"\end{table}").splitlines()


# Tables that go on a slide as they stand in micro-analysis/latex/: stem -> (file, caption).
TEXDIR = P.REPO_LATEX
AS_IS = {
    "fg2_2012_full": ("faber_gaubert_sector_tables.tex", "FG2. Co-movement of other sectors with tourism work, Census 2012"),
    "fg2_2022_full": ("faber_gaubert_sector_tables.tex", "FG2. Co-movement of other sectors with tourism work, Census 2022"),
    "gradient_change_full": ("model_tests_tables.tex", "Change in the Distance Gradient of Work: Linear Distance"),
}


def main() -> int:
    for stem, (name, caption) in AS_IS.items():
        f = standalone(stem, full_table(TEXDIR / name, caption), packages="adjustbox", varwidth=True)
        print(f"-> {f.with_suffix('.pdf')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
