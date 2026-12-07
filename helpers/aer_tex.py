"""
aer_tex.py -- the pieces every AER-format regression table in this project is built from.

Each analysis script reads its own results CSV and decides what goes in which row and column. This module only
formats: significance stars, the coefficient / standard error / p-value cells, the two table environments in use,
and the article document the tables are written into. Nothing here reads data or estimates anything.

    stars(p)                 *, **, *** at 10, 5, 1 percent (STAR_NOTE is the matching table note)
    cells(r, d)              [coef + stars, (se), [p]] from a results row with columns coef, se, p_wcb
    threeparttable(...)      table with the equation on its first row and notes below (the Lewis and FG tables)
    adjustbox_table(...)     table scaled to the page, with a label and notes below (sector and district tables)
    article(body, ...)       the full .tex document around a list of tables

Used by micro-analysis/census_park_regressions.py, model_tests.py, district_land_regressions.py,
faber_gaubert_sector.py and the scripts in micro-analysis/lewis/. Standalone slide versions of a table:
helpers/slide_tables.py.
"""
from __future__ import annotations

import pandas as pd

STAR_NOTE = r"*** $p<0.01$, ** $p<0.05$, * $p<0.1$"


def stars(p, math: bool = False) -> str:
    """Significance stars for p: *** below 0.01, ** below 0.05, * below 0.1, none if p is missing.
    math=True writes them as a superscript for use inside $...$ (^{***})."""
    if pd.isna(p):
        return ""
    s = "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""
    return f"^{{{s}}}" if math and s else s


def cells(r, d: int = 3, pval: bool = True, p_col: str = "p_wcb") -> list[str]:
    """The three cells of one coefficient: estimate with stars, (standard error), [p-value].

    r is a results row (coef, se and the p-value column p_col), or None for an empty column. The p-value cell is
    blank when the p-value is missing or pval=False. Stars always follow p_col (the wild cluster bootstrap p-value)."""
    if r is None:
        return ["", "", ""]
    p = r[p_col]
    pc = "" if pd.isna(p) or not pval else f"[{p:.3f}]"
    return [f"{r.coef:.{d}f}{stars(p)}", f"({r.se:.{d}f})", pc]


def threeparttable(caption, eq, ncol, head, body, notes, size=r"\footnotesize", tabcolsep=False,
                   clearpage=False) -> list[str]:
    """A float table: caption, the estimating equation across the first row, header, body, notes below.

    ncol is the number of numeric columns (one label column is added). tabcolsep=True narrows the column gap to
    4pt for wide tables. clearpage=True starts the next table on a new page. Returns the lines of the table."""
    gap = r"\setlength{\tabcolsep}{4pt}" if tabcolsep else ""
    return ([rf"\begin{{table}}[p]\centering{size}{gap}", rf"\caption{{{caption}}}", r"\begin{threeparttable}",
             rf"\begin{{tabular}}{{l{'c' * ncol}}}", r"\toprule",
             rf"\multicolumn{{{ncol + 1}}}{{c}}{{{eq}}} \\", r"\midrule"] + head + [r"\midrule"] + body +
            [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}\scriptsize", rf"\item \textit{{Notes:}} {notes}",
             r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}"] + ([r"\clearpage"] if clearpage else []))


def adjustbox_table(caption, label, ncols, header, lines, foot, notes, max_height="0.8") -> str:
    """A table placed here ([H]) and scaled down to fit the text width and max_height of the page height.

    foot holds the rows below the coefficients (N, means, fixed effects); when it is empty no rule is drawn for it.
    Returns the table as one string."""
    return "\n".join([r"\begin{table}[H]", r"\centering\footnotesize\setlength{\tabcolsep}{4pt}", rf"\caption{{{caption}}}",
                      rf"\label{{{label}}}", rf"\begin{{adjustbox}}{{max width=\textwidth, max totalheight={max_height}\textheight}}",
                      rf"\begin{{tabular}}{{l{'c' * ncols}}}", r"\toprule", *header, r"\midrule", *lines,
                      *([r"\midrule", *foot] if foot else []), r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
                      r"\begin{minipage}{0.97\textwidth}\scriptsize", rf"\textit{{Notes:}} {notes}", r"\end{minipage}",
                      r"\end{table}"])


def article(body, margin="0.6in", packages="booktabs,float,amsmath,graphicx,adjustbox",
            preamble=(r"\usepackage[font=small,labelfont=bf]{caption}",)) -> str:
    """A complete 11pt article holding the tables in body (strings). Compile with pdflatex."""
    return "\n".join([r"\documentclass[11pt]{article}", rf"\usepackage[margin={margin}]{{geometry}}",
                      rf"\usepackage{{{packages}}}", *preamble, r"\begin{document}", *body, r"\end{document}"])
