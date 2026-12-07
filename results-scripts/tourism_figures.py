"""
tourism_figures.py -- visitor spending and arrivals in Rwanda: all purposes ("total") and holiday.

    python results-scripts/tourism_figures.py            figures for the paper (6.5 to 7.2 inches wide)
    python results-scripts/tourism_figures.py --slides   the same figures drawn small (4.4 x 3.1 inches), so the text
                                                         stays readable at half a slide; written as <name>_slide.pdf
    output/figures/tourism_total_holiday_*.pdf (+ .png), output/figures/tourism_exports_share.pdf (+ .png),
    output/figures/tourism_park_revenue.pdf (+ .png)

Every figure shows the same two series in the same colours: TOTAL (all purposes of visit) and HOLIDAY.
Air and land are always added together.

Sources (all public; see the README of data/Publicly-Available-NISR/Travel-Expenditure-Survey-TES/)
  data/harmonized/tes/tes_travel_annual.csv           travel credit, US$ million, 2015-2025 (NISR Travel Expenditure
                                                      Survey releases, Table D1; balance of payments)
  data/harmonized/tes/tes_spend_purpose_quarter.csv   visitor spending by purpose, 2022 (annual), 2023-Q1 to 2026-Q2
  data/harmonized/tes/tes_cells_quarter.csv           arrivals by purpose and origin: 2022 (annual) and the six survey
                                                      quarters 2023-Q4, 2024-Q2, ..., 2026-Q2
  data/BNR/BNR_balance_of_payments_2026-09-10.xlsx    National Bank of Rwanda balance of payments (BPM6), US$ million,
                                                      annual 2017-2025: exports of goods and services, travel credit
  data/harmonized/rwanda-parks-tourism-rdb.xlsx       sheet park_revenue: revenue of the national parks, nominal US$
                                                      million, 2008-2025, as printed in the RDB annual reports (the
                                                      source page of every value is in sheet parks_long)

Definitions
  Total     non-resident visitors on any purpose (holiday, business, visiting friends and relatives, education,
            health, transit). Their spending is the travel credit of the balance of payments: tourism exports.
  Holiday   main purpose of the trip is holiday. Gorilla trekkers are a separate arrivals category whose spending
            NISR includes in Holiday, so they are counted as holiday arrivals.
  The split by purpose is published from 2022; before that only the total exists.

Figures
  tourism_total_holiday_spend_annual               spending per year, total 2015-2025 and holiday 2022-2025
  tourism_total_holiday_spend_quarterly            spending per quarter, 2023-Q1 to 2026-Q2
  tourism_total_holiday_spend_by_quarter_of_year   mean spending by calendar quarter, 2023-2025 (seasonality)
  tourism_total_holiday_arrivals                   arrivals in each survey quarter
  tourism_total_holiday_shares                     holiday share of arrivals and of spending, survey quarters pooled
  tourism_total_holiday_spend_per_visitor          spending per visitor in each survey quarter
  tourism_total_holiday_spend_by_origin_2022       spending by origin, 2022 (the only year published by purpose and origin)
  tourism_exports_share                            exports by year: tourism, other services, gold, other goods, 2017-2025
  tourism_park_revenue                             national park revenue by year, 2008-2025, with the part earned by
                                                   Volcanoes in the two years RDB published it (2017 and 2025)

This replaces the air-against-land figures of the earlier R script (tourism_figures.R, never merged into this
repository). The old files in output/figures/ are left in place.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths as P  # noqa: E402

TES = P.HARMONIZED / "tes"
SLIDE = False                       # set by --slides: small figures with short legend labels, suffix _slide
C_TOTAL, C_HOLIDAY, C_OTHER, INK = "#1b4965", "#2a9d8f", "#c9ced6", "#222222"   # same colours as steg_tourism_series.py
C_SERVICES, C_GOLD = "#6c9bd1", "#e0a526"                                      # exports chart only: other services, gold
L_TOTAL, L_HOLIDAY = "Total (all purposes)", "Holiday"
ORIGINS = ["North America", "Europe", "Rest of Africa", "EAC", "Asia", "Rest of the world"]
ORIGIN_LABELS = ["North\nAmerica", "Europe", "Rest of\nAfrica", "East African\nCommunity", "Asia", "Rest of\nthe world"]
QUARTER_LABELS = {"Q1": "Jan to Mar", "Q2": "Apr to Jun", "Q3": "Jul to Sep", "Q4": "Oct to Dec"}

plt.rcParams.update({"font.family": "sans-serif", "font.size": 9.5, "axes.labelsize": 9.5, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "legend.fontsize": 9, "axes.linewidth": 0.6, "pdf.fonttype": 42})
usd_m = FuncFormatter(lambda v, _: f"${v:,.0f}M")
usd = FuncFormatter(lambda v, _: f"${v:,.0f}")
thousands = FuncFormatter(lambda v, _: f"{v:,.0f}")
percent = FuncFormatter(lambda v, _: f"{v:.0f}%")


# ---- one look for every figure ---------------------------------------------------------------------------------
def new_axes(width=6.5, height=4.0):
    """White background, left and bottom axis lines only, no gridlines, no title (the caption goes in LaTeX)."""
    if SLIDE:
        width, height = 4.4, 3.1
    fig, ax = plt.subplots(figsize=(width, height))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=3, width=0.6, colors=INK)
    return fig, ax


def paired_bars(ax, labels, total, holiday, fmt, label_bars=True):
    """Total and holiday bars side by side at each label. A missing holiday value (NaN) draws no bar."""
    x = np.arange(len(labels))
    w = 0.38
    bt = ax.bar(x - w / 2, total, w, color=C_TOTAL, label=L_TOTAL)
    bh = ax.bar(x + w / 2, holiday, w, color=C_HOLIDAY, label=L_HOLIDAY)
    if label_bars:
        for bars, values in ((bt, total), (bh, holiday)):
            ax.bar_label(bars, labels=["" if pd.isna(v) else fmt(v) for v in values], padding=2, fontsize=7.5, color=INK)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, np.nanmax(np.r_[total, holiday]) * 1.12)
    ax.margins(x=0.02)


def finish(fig, ax, name, legend=True):
    """Legend below the plot without a box; write the PDF (for LaTeX) and a PNG (for a quick look)."""
    if legend:
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, handlelength=1.2)
    fig.tight_layout()
    name = name + ("_slide" if SLIDE else "")
    for ext in ("pdf", "png"):
        fig.savefig(P.FIGS / f"{name}.{ext}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print(f"written {P.FIGS / name}.pdf")


# ---- data ------------------------------------------------------------------------------------------------------
def load():
    """Spending (US$ million) and arrivals, total and holiday, air and land added together."""
    pu = pd.read_csv(TES / "tes_spend_purpose_quarter.csv")
    spend = (pu[(pu.flow == "credit") & (pu["mode"] == "all") & pu.purpose.isin(["All", "Holiday"])]
             .pivot(index="period", columns="purpose", values="spend_usd_m")
             .rename(columns={"All": "total", "Holiday": "holiday"}))

    ce = pd.read_csv(TES / "tes_cells_quarter.csv")
    vis = ce[ce.traveller_type == "non-resident visitor"]
    # survey quarters: the "All" purpose row is not published, so total arrivals are the sum over purposes
    q = vis[(vis.period != "2022") & (vis.country_group == "All") & (vis.purpose != "All")]
    arrivals = pd.DataFrame({
        "total": q.groupby("period").travellers.sum(),
        "holiday": q[q.purpose.isin(["Holiday", "Gorilla"])].groupby("period").travellers.sum()})

    o = vis[(vis.period == "2022") & vis.country_group.isin(ORIGINS) & vis.purpose.isin(["All", "Holiday"])]
    origin = (o.groupby(["country_group", "purpose"]).spend_usd_m.sum().unstack()
              .rename(columns={"All": "total", "Holiday": "holiday"}).reindex(ORIGINS))

    annual = pd.read_csv(TES / "tes_travel_annual.csv").set_index("year").credit
    return spend, arrivals, origin, annual


def full_year_holiday(spend):
    """Holiday spending per calendar year: the 2022 annual figure, and the sum of quarters where all four exist."""
    out = {2022: spend.loc["2022", "holiday"]}
    quarters = spend.drop(index="2022")
    for year, g in quarters.groupby(quarters.index.str[:4]):
        if len(g) == 4:
            out[int(year)] = g.holiday.sum()
    return pd.Series(out)


# ---- figures ---------------------------------------------------------------------------------------------------
def fig_spend_annual(spend, annual):
    holiday = full_year_holiday(spend).reindex(annual.index)        # NaN before 2022: split not published
    fig, ax = new_axes(7.2, 4.0)
    paired_bars(ax, annual.index, annual.values, holiday.values, lambda v: f"{v:,.0f}")
    ax.set_ylabel("Visitor spending (US$ million)")
    ax.yaxis.set_major_formatter(usd_m)
    handles, _ = ax.get_legend_handles_labels()
    holiday_label = "Holiday (published from 2022)" if SLIDE else "Holiday (split by purpose published from 2022)"
    ax.legend(handles, [L_TOTAL, holiday_label], loc="upper center", bbox_to_anchor=(0.5, -0.1),
              ncol=1 if SLIDE else 2, frameon=False, handlelength=1.2)
    if SLIDE:
        ax.set_xticks(np.arange(len(annual)), [f"'{str(y)[2:]}" for y in annual.index])   # '15, '16, ...: room is short
    finish(fig, ax, "tourism_total_holiday_spend_annual", legend=False)
    share = (holiday / annual).dropna()
    print("  holiday share of total spending: " + ", ".join(f"{y} {s:.0%}" for y, s in share.items()))


def fig_spend_quarterly(spend):
    q = spend.drop(index="2022")
    fig, ax = new_axes(7.2, 4.0)
    x = np.arange(len(q))
    ax.plot(x, q.total, "-o", color=C_TOTAL, lw=2, ms=4.5, label=L_TOTAL)
    ax.plot(x, q.holiday, "--s", color=C_HOLIDAY, lw=2, ms=4.5, label=L_HOLIDAY)
    ax.set_xticks(x, [p.replace("-", "\n") for p in q.index])
    ax.set_ylim(0, q.total.max() * 1.1)
    ax.set_ylabel("Visitor spending in the quarter (US$ million)")
    ax.yaxis.set_major_formatter(usd_m)
    finish(fig, ax, "tourism_total_holiday_spend_quarterly")


def fig_spend_by_quarter_of_year(spend):
    q = spend.drop(index="2022")
    q = q[q.index.str[:4].isin(["2023", "2024", "2025"])]            # the three full years
    quarter = q.index.str[5:]
    mean = q.groupby(quarter).mean()
    fig, ax = new_axes()
    paired_bars(ax, [f"{k}\n{QUARTER_LABELS[k]}" for k in mean.index], mean.total.values, mean.holiday.values,
                lambda v: f"{v:,.0f}", label_bars=False)                # no value labels: the dots sit at the bar tops
    # one dot per year, so the spread behind each mean is visible
    pos = {k: i for i, k in enumerate(mean.index)}
    ax.scatter([pos[k] - 0.19 for k in quarter], q.total, s=9, color=INK, zorder=3)
    ax.scatter([pos[k] + 0.19 for k in quarter], q.holiday, s=9, color=INK, zorder=3)
    ax.set_ylim(0, q.total.max() * 1.12)
    ax.set_ylabel("Visitor spending in the quarter (US$ million),\nmean of 2023-2025; dots are single years")
    ax.yaxis.set_major_formatter(usd_m)
    finish(fig, ax, "tourism_total_holiday_spend_by_quarter_of_year")


def fig_arrivals(arrivals):
    fig, ax = new_axes()
    paired_bars(ax, [p.replace("-", "\n") for p in arrivals.index], arrivals.total.values / 1e3,
                arrivals.holiday.values / 1e3, lambda v: f"{v:,.0f}")
    ax.set_ylabel("Non-resident visitor arrivals in the quarter (thousand)")
    ax.yaxis.set_major_formatter(thousands)
    finish(fig, ax, "tourism_total_holiday_arrivals")


def fig_shares(spend, arrivals):
    """Holiday share of arrivals and of spending, pooled over the survey quarters (the quarters with arrivals)."""
    s = spend.loc[arrivals.index]
    shares = [100 * arrivals.holiday.sum() / arrivals.total.sum(), 100 * s.holiday.sum() / s.total.sum()]
    fig, ax = new_axes(4.6, 4.0)
    bars = ax.bar(["Arrivals", "Spending"], shares, 0.5, color=C_HOLIDAY)
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in shares], padding=3, fontsize=10, color=INK)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(percent)
    ax.set_ylabel(f"Holiday visitors, share of all visitors\n({arrivals.index[0]} to {arrivals.index[-1]}, survey quarters)")
    finish(fig, ax, "tourism_total_holiday_shares", legend=False)
    print(f"  holiday share of arrivals {shares[0]:.1f}%, of spending {shares[1]:.1f}%")


def fig_spend_per_visitor(spend, arrivals):
    per = spend.loc[arrivals.index] * 1e6 / arrivals                  # US$ per visitor, same quarter
    fig, ax = new_axes()
    paired_bars(ax, [p.replace("-", "\n") for p in per.index], per.total.values, per.holiday.values,
                lambda v: f"${v:,.0f}")
    ax.set_ylabel("Spending per visitor (US$)")
    ax.yaxis.set_major_formatter(usd)
    finish(fig, ax, "tourism_total_holiday_spend_per_visitor")
    print("  per visitor, mean of survey quarters: total ${:,.0f}, holiday ${:,.0f}".format(per.total.mean(), per.holiday.mean()))


def fig_spend_by_origin(origin):
    fig, ax = new_axes()
    paired_bars(ax, ORIGIN_LABELS, origin.total.values, origin.holiday.values, lambda v: f"{v:,.0f}")
    ax.set_ylabel("Visitor spending in 2022 (US$ million)")
    ax.yaxis.set_major_formatter(usd_m)
    finish(fig, ax, "tourism_total_holiday_spend_by_origin_2022")


def bnr_credit(bop, item):
    """Annual credit (US$ million) of one balance-of-payments item, by year.

    In the BNR workbook every item sits in column A and is followed by its own Credit and Debit rows; row 7 names
    the periods ("2017Q1", ..., "2017A"), and the annual columns end in "A".
    """
    labels = bop.iloc[:, 0].map(lambda v: "" if pd.isna(v) else str(v).strip())
    rows = labels.index[labels == item]
    assert len(rows) == 1, (item, len(rows))                       # the item name must be unique in the sheet
    assert labels[rows[0] + 1] == "Credit", (item, labels[rows[0] + 1])
    periods = bop.iloc[7]
    annual_cols = [c for c in bop.columns if isinstance(periods[c], str) and periods[c].endswith("A")]
    return pd.Series(bop.loc[rows[0] + 1, annual_cols].astype(float).values,
                     index=[int(periods[c][:4]) for c in annual_cols])


def fig_exports_share(annual):
    """Exports of goods and services by year, stacked: tourism, other services, gold, other goods.

    Tourism (the travel credit) and other services sit at the bottom, so the two blue segments together are
    services exports. Two shares are written on each bar: tourism in services exports (inside the tourism
    segment) and tourism in all exports (above the bar).
    """
    bop = pd.read_excel(P.tourism("BNR_balance_of_payments_2026-09-10.xlsx"), header=None)
    exports, services = bnr_credit(bop, "Goods and services"), bnr_credit(bop, "Services")
    goods = exports - services          # "Goods" names two rows in the sheet, so goods are taken as the remainder
    tourism, gold = bnr_credit(bop, "Travel"), bnr_credit(bop, "Nonmonetary gold")
    # the central bank's travel credit is the survey's annual total (Table D1), to within 1%
    assert ((tourism / annual.reindex(tourism.index) - 1).abs() < 0.01).all()
    segments = [("Tourism" if SLIDE else "Tourism (spending by non-resident visitors)", tourism, C_TOTAL),
                ("Other services", services - tourism, C_SERVICES),
                ("Gold", gold, C_GOLD),
                ("Other goods", goods - gold, C_OTHER)]
    share_exports, share_services = 100 * tourism / exports, 100 * tourism / services

    fig, ax = new_axes(7.2, 4.4)
    x = np.arange(len(exports))
    bottom = pd.Series(0.0, index=exports.index)
    for label, values, colour in segments:
        ax.bar(x, values, 0.66, bottom=bottom, color=colour, label=label, edgecolor="white", linewidth=0.8)
        bottom = bottom + values
    for xi, year in zip(x, exports.index):
        ax.text(xi, exports[year] + exports.max() * 0.015, f"{share_exports[year]:.0f}%", ha="center", va="bottom",
                fontsize=8 if SLIDE else 9, color=INK)
        small = tourism[year] < 0.05 * exports.max()                 # 2020 and 2021: a thin segment needs smaller type
        ax.text(xi, tourism[year] / 2, f"{share_services[year]:.0f}%", ha="center", va="center_baseline",
                fontsize=(5 if small else 6.5) if SLIDE else (5.5 if small else 7.5), color="white", fontweight="bold")
    ax.set_xticks(x, [f"'{str(y)[2:]}" for y in exports.index] if SLIDE else exports.index)
    ax.set_ylim(0, exports.max() * 1.1)
    ax.set_ylabel("Exports of goods and services\n(US$ million)" if SLIDE else "Exports of goods and services (US$ million)")
    ax.yaxis.set_major_formatter(usd_m)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, frameon=False, handlelength=1.2)
    if not SLIDE:                                                    # on a slide the note goes in the slide text
        ax.text(0.5, -0.31, "Above each bar: tourism as a share of all exports. Inside the tourism segment: "
                "tourism as a share of services exports.", transform=ax.transAxes, ha="center", va="top", fontsize=8, color=INK)
    finish(fig, ax, "tourism_exports_share", legend=False)
    out = pd.DataFrame({"exports_usd_m": exports.round(0), "services_usd_m": services.round(0), "gold_usd_m": gold.round(0),
                        "tourism_usd_m": tourism.round(1), "share_of_exports_pct": share_exports.round(1),
                        "share_excl_gold_pct": (100 * tourism / (exports - gold)).round(1),
                        "share_of_services_pct": share_services.round(1)})
    print(out.to_string())


def fig_park_revenue():
    """Revenue of the national parks by year, with the part earned by Volcanoes National Park where published.

    This is what the parks themselves earn (permits and entry fees), a small part of visitor spending: US$ 40.8
    million in 2025 against a travel credit of US$ 604 million. RDB prints the total for every year but
    the split by park only occasionally, so the Volcanoes segment exists for 2017 and 2025 only. Values are
    nominal and as printed; the 2008-2018 totals are rounded to US$ 1 million in the source chart.
    """
    d = pd.read_excel(P.HARMONIZED / "rwanda-parks-tourism-rdb.xlsx", sheet_name="park_revenue")
    d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy()     # drop the blank row and the notes row
    d["year"] = d.year.astype(int)
    d = d.set_index("year").sort_index()
    total, volcanoes = d["All parks (USD m)"].astype(float), d["Volcanoes (USD m)"].astype(float)
    assert total.notna().all() and (volcanoes.dropna() <= total[volcanoes.notna()]).all()
    share = (100 * volcanoes / total).dropna()

    fig, ax = new_axes(7.2, 4.0)
    x = np.arange(len(total))
    bars = ax.bar(x, total, 0.7, color=C_TOTAL, label="All national parks")
    ax.bar(x, volcanoes, 0.7, color=C_HOLIDAY,
           label="Volcanoes (2017 and 2025 only)" if SLIDE else "Of which Volcanoes National Park (published for 2017 and 2025 only)")
    # whole numbers where the source chart is rounded, one decimal where the report prints one
    ax.bar_label(bars, labels=[f"{v:.0f}" if v == round(v) else f"{v:.1f}" for v in total], padding=2,
                 fontsize=5.5 if SLIDE else 7.5, color=INK)
    for year, pct in share.items():
        # written upwards: the bar is narrower than the label
        ax.text(total.index.get_loc(year), volcanoes[year] / 2, f"{pct:.0f}%", ha="center", va="center", rotation=90,
                fontsize=7 if SLIDE else 9, color="white", fontweight="bold")
    ax.set_xticks(x, [f"'{str(y)[2:]}" for y in total.index])
    if SLIDE:
        ax.tick_params(axis="x", labelsize=7)
    ax.set_ylim(0, total.max() * 1.1)
    ax.set_ylabel("National park revenue (US$ million)")
    ax.yaxis.set_major_formatter(usd_m)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=1, frameon=False, handlelength=1.2)
    finish(fig, ax, "tourism_park_revenue", legend=False)
    print(pd.DataFrame({"all_parks_usd_m": total, "volcanoes_usd_m": volcanoes, "volcanoes_share_pct": share.round(1)})
          .dropna(how="all").to_string())


def main():
    global SLIDE
    SLIDE = "--slides" in sys.argv
    spend, arrivals, origin, annual = load()
    # the quarterly by-purpose totals must agree with the annual travel credit (Table D1) to within 1%:
    # NISR revises the annual table in later releases (2024: quarters sum to 577.4, Table D1 has 579.5)
    check = spend.drop(index="2022").groupby(lambda p: int(p[:4])).total.agg(["sum", "count"])
    for year, row in check[check["count"] == 4].iterrows():
        assert abs(row["sum"] / annual[year] - 1) < 0.01, (year, row["sum"], annual[year])
        print(f"  check {year}: quarters sum to {row['sum']:.1f}, annual table {annual[year]:.1f}")
    fig_spend_annual(spend, annual)
    fig_spend_quarterly(spend)
    fig_spend_by_quarter_of_year(spend)
    fig_arrivals(arrivals)
    fig_shares(spend, arrivals)
    fig_spend_per_visitor(spend, arrivals)
    fig_spend_by_origin(origin)
    fig_exports_share(annual)
    fig_park_revenue()


if __name__ == "__main__":
    main()
