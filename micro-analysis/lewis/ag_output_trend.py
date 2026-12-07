"""
ag_output_trend.py -- national crop output against the share of adults who farm, 2017-2024.

Question: as work moves out of farming, does crop output fall, hold or grow?

Output (published). NISR Seasonal Agricultural Survey annual reports, Table 0 "Production for major crops (MT)",
  national, by season (A, B, C). Each report prints three years, so the five reports held cover 2017-2024:
    2019 report -> 2017, 2018, 2019      2020 report -> 2018, 2019, 2020      2021 report -> 2019, 2020, 2021
    2022 report -> 2020, 2021, 2022      2024 report -> 2022, 2023, 2024
  Where two reports print the same cell and differ, the LATEST report is kept (NISR revisions), and every such cell is
  logged. NISR's estimator is yield x harvested area by district, summed.
  The reports are PDFs in <NISR>/Season-Agriculture-Survey-SAS/zz_Reports/. They are read with `pdftotext -layout`
  (poppler). The parsed table is written to data/harmonized/analysis-panels/sas_published_production.csv so the rest
  of the script, and any later use, does not need poppler.

Two aggregates, both annual (seasons A + B + C):
  tonnes       sum over the 15 major crop lines (banana counted once, not also by type).
  index        fixed-price quantity index, 2017 = 100: sum_c p_c q_ct / sum_c p_c q_c,2017. Bananas enter by type
               (cooking, dessert, for beer), so 17 items. p_c is the median farm-gate selling price per kg in the
               survey microdata, 2018-2022 pooled (sas_selling_price_2018_2022, where codes 998, 999, 9998, 9999 are
               missing). Prices are fixed, so the index moves only with quantities.

Check against the microdata. Sum of plot production x plot weight in SAS_pooled_plotcrop.dta, all crops, by year.
  This is NOT NISR's estimator and covers more crops, so it is a cross-check of level and direction only.
  2017-2018 plot weights come from the screening file and reproduce only about half of the published total, so the
  microdata total is not usable for those two years. The published series is the one reported.

Farm labour. Pooled Labour Force Survey (3_Final/LFS_pooled_person.dta), ages 16-64, outside Kigali City (districts
  11-13 dropped, as everywhere in this project). Groups as in lewis_lfs_subsistence.py:
    market farming   employed, main job in ISIC section A, split by status in employment in the main job
                     (lfs_employment_status_2017_2024) into
                       farm employee   employee or paid apprentice (codes 1, 2)
                       own account     employer, own-account worker, cooperative member, contributing family
                                       worker, other (codes 3-7)
    subsistence      NISR subsistence foodstuff producer flag, and not employed
  Shares are weighted means over ALL interviews of the year (the annual average of the survey rounds), not the
  first visit only. 2019 has no subsistence flag, so 2019 is missing.
  Headcounts are the share times the weighted number of adults 16-64 outside Kigali City. Within a year the weights
  sum to the resident population over all rounds together.

Cropland. GLAD land cover collapsed to sectors (analysis-panels/sector_cropland_builtup_glclu.csv, built by
  sector_panel.py), 381 sectors outside Kigali City: total cropland hectares and share of usable (non-park) land,
  2000-2020. Printed only, since it is a different period from the output series.

Sections (python micro-analysis/lewis/ag_output_trend.py --list)
  published  parse the reports -> data/harmonized/analysis-panels/sas_published_production.csv
  series     annual series -> micro-analysis/latex/ag_output_trend.csv (the numbers on the slide), and the checks, printed
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[2]  # repository root
sys.path.insert(0, str(ROOT))
import paths as P  # noqa: E402

SAS = P.NISR / "Season-Agriculture-Survey-SAS"
REPORT_DIR = SAS / "zz_Reports"
PLOTCROP = SAS / "3_Final" / "SAS_pooled_plotcrop.dta"
LFS = P.NISR / "Labour-Force-Survey-LFS" / "3_Final" / "LFS_pooled_person.dta"
PUBLISHED = P.HARM_PANELS / "sas_published_production.csv"
SERIES = P.REPO_LATEX / "ag_output_trend.csv"
CROPLAND = P.HARM_PANELS / "sector_cropland_builtup_glclu.csv"

# report file -> the three years its Table 0 prints, left to right. Later entries are later reports.
REPORTS = {
    "SAS_2019_annual_report_published.pdf": [2017, 2018, 2019],
    "SAS_2020_usas_annual_report.pdf": [2018, 2019, 2020],
    "SAS_2021_annual_report.pdf": [2019, 2020, 2021],
    "SAS_2022_annual_report.pdf": [2020, 2021, 2022],
    "NISR_2024_seasonal-agriculture.pdf": [2022, 2023, 2024],
}
BANANA_TYPES = ["Cooking banana", "Dessert banana", "Banana for beer"]
RENAME = {"Beans": "Bean", "Peas": "Pea"}                      # the reports switch between singular and plural
MISSING_PRICE = {998, 999, 9998, 9999}
KIGALI = {11, 12, 13}

# survey crop name (lower case) -> published crop line, for the price of each line
PRICE_MAP = {
    "maize": "Maize", "sorghum": "Sorghum", "paddy rice": "Paddy Rice", "wheat": "Wheat", "cassava": "Cassava",
    "sweet potato": "Sweet potato", "irish potato": "Irish potato", "taro": "Yams & Taro", "yam": "Yams & Taro",
    "yams": "Yams & Taro", "cooking banana": "Cooking banana", "dessert banana": "Dessert banana",
    "banana for beer": "Banana for beer", "bush bean": "Bean", "climbing bean": "Bean", "pea": "Pea",
    "groundnut": "Groundnut", "soybean": "Soybean",
    "tomato": "Vegetables", "eggplant": "Vegetables", "cabbage": "Vegetables", "onion": "Vegetables",
    "amaranth": "Vegetables", "carrot": "Vegetables", "sweet pepper": "Vegetables", "french beans": "Vegetables",
    "french bean": "Vegetables", "beet root": "Vegetables", "garlic": "Vegetables", "pumpkin": "Vegetables",
    "spinach": "Vegetables", "pepper": "Vegetables",
    "pineapple": "Fruits", "mango": "Fruits", "avocado": "Fruits", "passion fruits": "Fruits",
    "passion fruit": "Fruits", "orange": "Fruits", "papaya": "Fruits", "tree tomato": "Fruits",
    "water melon": "Fruits",
}


def log(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------------------------------------- published
_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+|-)(?![\w.])")


def _parse_report(pdf: Path, years: list) -> pd.DataFrame:
    """Table 0, block 'Production for major crops (MT)': one row per crop, nine columns (3 years x seasons A, B, C).

    Empty cells are sometimes a dash and sometimes blank, so a row can hold fewer than nine tokens. Each number is
    therefore assigned to a column by where it ENDS on the line (the columns are right-aligned): the end positions
    of all numbers in the block are clustered, and the block must give exactly nine clusters.
    """
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    lines = text.split("\n")
    is_toc = lambda l: "...." in l or "…" in l                 # noqa: E731  (table-of-contents lines)
    i0 = next(i for i, l in enumerate(lines) if "Production for major crops" in l and not is_toc(l))
    i1 = next(i for i in range(i0 + 1, len(lines)) if "Yield for major crops" in lines[i])
    rows = []
    for l in lines[i0 + 1:i1]:
        m = re.match(r"\s*(?:\d\s+)?([A-Za-z&][A-Za-z& ]*?)\s{2,}(.*)$", l)
        if m:
            off = l.index(m.group(2))
            rows.append((m.group(1).strip(), [(off + t.end(), t.group(1)) for t in _NUM.finditer(m.group(2))]))
    ends = sorted(e for _, toks in rows for e, _ in toks)
    clusters = [[ends[0]]]
    for e in ends[1:]:
        clusters[-1].append(e) if e - clusters[-1][-1] <= 5 else clusters.append([e])
    centres = [np.median(c) for c in clusters]
    if len(centres) != 9:
        raise RuntimeError(f"{pdf.name}: expected 9 columns in Table 0, found {len(centres)}")
    out = []
    for crop, toks in rows:
        for e, v in toks:
            if v == "-":
                continue
            k = int(np.argmin([abs(e - c) for c in centres]))
            out.append({"report": pdf.name, "crop": RENAME.get(crop, crop), "year": years[k // 3],
                        "season": "ABC"[k % 3], "tonnes": int(v.replace(",", ""))})
    return pd.DataFrame(out)


def section_published():
    raw = pd.concat([_parse_report(REPORT_DIR / f, y).assign(order=i) for i, (f, y) in enumerate(REPORTS.items())])
    g = raw.sort_values("order").groupby(["year", "season", "crop"])
    d = g.agg(tonnes=("tonnes", "last"), report=("report", "last"), n_reports=("tonnes", "size"),
              tonnes_min=("tonnes", "min"), tonnes_max=("tonnes", "max")).reset_index()
    rev = d[d.tonnes_min != d.tonnes_max]
    log(f"published cells: {len(d)}, printed in more than one report: {(d.n_reports > 1).sum()}, "
        f"revised between reports: {len(rev)} (latest kept)")
    for r in rev.itertuples():
        log(f"  revised: {r.year} {r.season} {r.crop}: {r.tonnes_min:,} to {r.tonnes_max:,}, kept {r.tonnes:,}")
    # completeness: 15 major lines in seasons A and B of every year
    major = d[~d.crop.isin(BANANA_TYPES)]
    n = major[major.season.isin(["A", "B"])].groupby(["year", "season"]).crop.nunique()
    assert (n == 15).all(), n[n != 15]
    P.check_writable(PUBLISHED)
    d.to_csv(PUBLISHED, index=False)
    log(f"-> {PUBLISHED}")


# ------------------------------------------------------------------------------------------------- series
def _prices(d: pd.DataFrame) -> pd.Series:
    """Median selling price per kg (RWF) of each published crop line, survey records 2018-2022."""
    p = pd.to_numeric(d.sas_selling_price_2018_2022, errors="coerce")
    ok = p.gt(0) & ~p.isin(MISSING_PRICE)
    item = d.sas_crop_name.astype(str).str.strip().str.lower().map(PRICE_MAP)
    t = pd.DataFrame({"item": item[ok], "price": p[ok]}).dropna()
    s = t.groupby("item").price.agg(["median", "size"])
    log("median selling price, RWF per kg (records):")
    for k, r in s.iterrows():
        log(f"  {k:16s} {r['median']:6.0f}  ({int(r['size']):,})")
    return s["median"]


def _farm_shares() -> pd.DataFrame:
    cols = ["lfs_year", "lfs_district", "lfs_age", "lfs_weight", "lfs_labour_force_status",
            "lfs_isic_section_main_job", "lfs_subsistence_producer", "lfs_employment_status_2017_2024"]
    d, _ = pyreadstat.read_dta(str(LFS), usecols=cols)
    d = d[d.lfs_age.between(16, 64) & ~d.lfs_district.isin(KIGALI) & d.lfs_weight.gt(0)]
    emp = d.lfs_labour_force_status.eq(1)
    mkt = emp & d.lfs_isic_section_main_job.eq(1)
    employee = d.lfs_employment_status_2017_2024.isin([1, 2])
    d = d.assign(market=mkt.astype(float), employee=(mkt & employee).astype(float),
                 own=(mkt & ~employee).astype(float),
                 subs=(d.lfs_subsistence_producer.eq(1) & ~emp).astype(float))
    no_flag = d.lfs_subsistence_producer.isna().groupby(d.lfs_year).transform("all")      # 2019
    d.loc[no_flag, "subs"] = np.nan
    wm = lambda x: np.average(x, weights=d.loc[x.index, "lfs_weight"]) if x.notna().all() else np.nan  # noqa: E731
    s = d.groupby("lfs_year").agg(share_market_farm=("market", wm), share_farm_employee=("employee", wm),
                                  share_farm_own_account=("own", wm), share_subsistence=("subs", wm),
                                  lfs_interviews=("market", "size"))
    s[["share_market_farm", "share_farm_employee", "share_farm_own_account", "share_subsistence"]] *= 100
    s["share_farm"] = s.share_market_farm + s.share_subsistence
    # Headcounts. Within a year lfs_weight sums to the resident population over all rounds together (2022: 13.1
    # million, against 13.2 million in the 2022 Census), so the weighted sum of a group is its number of persons.
    s["adults_16_64"] = d.groupby("lfs_year").lfs_weight.sum()
    for k in ("market_farm", "farm_employee", "farm_own_account", "subsistence", "farm"):
        s[f"n_{k}"] = s[f"share_{k}"] / 100 * s.adults_16_64
    s.index = s.index.astype(int).rename("year")
    return s


def _cropland() -> pd.DataFrame:
    d = pd.read_csv(CROPLAND)
    d = d[d.group != "Kigali"]
    assert d.sid.nunique() == 381, d.sid.nunique()
    g = d.groupby("year")[["crop", "usable"]].sum()
    return pd.DataFrame({"cropland_ha": g.crop, "cropland_share": 100 * g.crop / g.usable})


def section_series():
    pub = pd.read_csv(PUBLISHED)
    wide = pub.groupby(["year", "crop"]).tonnes.sum().unstack("crop")                 # seasons A + B + C
    major = wide.drop(columns=BANANA_TYPES)
    out = pd.DataFrame({"tonnes": major.sum(axis=1)})
    out["tonnes_index"] = 100 * out.tonnes / out.tonnes.loc[2017]

    d, _ = pyreadstat.read_dta(str(PLOTCROP), usecols=["sas_year", "sas_crop_name", "sas_weight",
                                                       "sas_production_kg", "sas_selling_price_2018_2022"])
    price = _prices(d)
    items = wide.drop(columns=["Banana"])                                             # bananas by type: 17 items
    assert set(items.columns) == set(price.index), set(items.columns) ^ set(price.index)
    value = (items * price).sum(axis=1)
    out["fixed_price_index"] = 100 * value / value.loc[2017]

    micro = (d.sas_production_kg * d.sas_weight).groupby(d.sas_year).sum() / 1e3
    out["microdata_tonnes"] = micro.reindex(out.index)
    out["microdata_over_published"] = out.microdata_tonnes / out.tonnes

    out = out.join(_farm_shares(), how="left")
    out.round(3).to_csv(SERIES)
    log(f"-> {SERIES}")
    pd.set_option("display.width", 200)
    log(out.round(1).to_string())
    log("\nannual tonnes by crop line (thousand):")
    log((major / 1e3).round(0).astype(int).to_string())
    log("\nadults 16-64 outside Kigali City and those who farm (thousand):")
    log((out[["adults_16_64", "n_subsistence", "n_farm_employee", "n_farm_own_account", "n_market_farm",
              "n_farm"]] / 1e3).round(0).to_string())
    sh = ["share_subsistence", "share_farm_employee", "share_farm_own_account", "share_market_farm", "share_farm"]
    log("\nshare of adults 16-64, %:")
    log(out[sh].round(1).to_string())
    ch = pd.DataFrame({"number_pct": 100 * (out.loc[2024] / out.loc[2017] - 1), "level_diff": out.loc[2024] - out.loc[2017]})
    log("\nchange 2017 to 2024 (number_pct for headcounts, level_diff in percentage points for shares):")
    log(ch.loc[["adults_16_64", "n_subsistence", "n_farm_employee", "n_farm_own_account", "n_farm"] + sh].round(1).to_string())
    log(f"\nchange 2017 to 2024: tonnes {100 * (out.tonnes.loc[2024] / out.tonnes.loc[2017] - 1):+.1f}%, "
        f"fixed-price index {out.fixed_price_index.loc[2024] - 100:+.1f}%, "
        f"farm share {out.share_farm.loc[2017]:.1f} to {out.share_farm.loc[2024]:.1f}, "
        f"subsistence {out.share_subsistence.loc[2017]:.1f} to {out.share_subsistence.loc[2024]:.1f}, "
        f"market farming {out.share_market_farm.loc[2017]:.1f} to {out.share_market_farm.loc[2024]:.1f}")
    c = _cropland()
    log("\ncropland, 381 sectors outside Kigali City (GLAD):")
    log(c.round(1).to_string())
    log(f"change 2000 to 2020: {100 * (c.cropland_ha.loc[2020] / c.cropland_ha.loc[2000] - 1):+.1f}% in hectares")


SECTIONS = {"published": section_published, "series": section_series}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", nargs="+", choices=list(SECTIONS))
    a.add_argument("--list", action="store_true")
    args = a.parse_args()
    if args.list:
        print("\n".join(SECTIONS))
        return 0
    for k in args.only or SECTIONS:
        SECTIONS[k]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
