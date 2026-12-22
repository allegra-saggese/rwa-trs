"""Shade the key coefficients of the generated slide tables.

Input : docs/latex/slide_tables/<table>.pdf, written by the regression scripts.
Output: <out_dir>/<plain name>.pdf, the same page with a shaded box behind the
        coefficient, its standard error and its p-value.

The table itself is never retyped. Each cell is found by its printed text with
`pdftotext -bbox`, so if a rerun changes an estimate the script stops instead of
shading the wrong cell.

Usage: python helpers/highlight_tables.py <out_dir>
Needs: pdftotext (poppler) and pdflatex.
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TABLES = Path(__file__).resolve().parents[1] / "docs/latex/slide_tables"
SHADE = "221,200,240"   # a darker version of the callout purple in the deck

# output name: (source table, printed estimates to shade)
JOBS = {
    "table-wage-gaps-highlighted":
        ("lewis_w3_slide", ["0.650***", "0.475***", "0.417***", "0.113***"]),
    "table-services-near-park-highlighted":
        ("census_d1_slide", ["0.307***", "0.240**", "0.057"]),
    "table-who-fills-jobs-highlighted":
        ("census_d1m_2012_slide", ["2.41**", "1.45**", "0.58*", "0.38"]),
    "table-tourism-other-sectors-highlighted":
        ("fg2_2012_slide", ["7.31***", "2.22***", "-13.31***"]),
    "table-farm-production-highlighted":
        ("lewis_w1_slide", ["0.480***", "0.399***", "0.345***", "0.397***"]),
    "table-log-odds-highlighted":
        ("census_d1lo_full", ["0.498***", "0.406**", "0.194"]),
}
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" '
                  r'yMax="([\d.]+)">(.*?)</word>')


def words(pdf):
    """Page height and every printed word with its box (points, y from the top)."""
    out = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"],
                         check=True, capture_output=True, text=True).stdout
    height = float(re.search(r'<page width="[\d.]+" height="([\d.]+)"', out)[1])
    return height, [(*map(float, m[:4]), html.unescape(m[4]).replace("−", "-"))
                    for m in WORD.findall(out)]


def cell_box(ws, text):
    """Box around an estimate and the standard error and p-value under it."""
    hit = [w for w in ws if w[4] == text]
    if len(hit) != 1:
        raise SystemExit(f"{text} is printed {len(hit)} times, expected once")
    x0, y0, x1, y1, _ = hit[0]
    mid = (x0 + x1) / 2
    below = [w for w in ws if w[0] - 6 < mid < w[2] + 6 and y0 < w[1] < y0 + 17
             and w[4][0] in "(["]
    if len(below) not in (1, 2):   # controls print no p-value
        raise SystemExit(f"no standard error under {text}")
    return (min(x0, *(w[0] for w in below)), y0,
            max(x1, *(w[2] for w in below)), max(w[3] for w in below))


def main(out_dir):
    for name, (src, cells) in JOBS.items():
        pdf = TABLES / f"{src}.pdf"
        height, ws = words(pdf)
        fills = "\n".join(
            rf"\fill[keycell,rounded corners=1.5pt] ({x0-2}bp,{height-y1-0.5}bp) "
            rf"rectangle ({x1+2}bp,{height-y0+0.8}bp);"
            for x0, y0, x1, y1 in (cell_box(ws, c) for c in cells))
        tex = "\n".join([
            r"\documentclass{standalone}", r"\usepackage{tikz}",
            rf"\definecolor{{keycell}}{{RGB}}{{{SHADE}}}", r"\begin{document}",
            r"\begin{tikzpicture}[inner sep=0pt,outer sep=0pt]",
            rf"\node[anchor=south west] at (0,0) {{\phantom{{\includegraphics{{{pdf}}}}}}};",
            fills,
            rf"\node[anchor=south west] at (0,0) {{\includegraphics{{{pdf}}}}};",
            r"\end{tikzpicture}", r"\end{document}"])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "t.tex").write_text(tex)
            subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "t.tex"],
                           cwd=tmp, check=True, capture_output=True)
            (Path(out_dir) / f"{name}.pdf").write_bytes((Path(tmp) / "t.pdf").read_bytes())
        print(name)


if __name__ == "__main__":
    main(sys.argv[1])
