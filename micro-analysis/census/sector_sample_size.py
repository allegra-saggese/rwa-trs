"""
sector_sample_size.py -- is the 10% Census sample large enough to work at the sector level?

Design (NISR statements for data users, Census-PHC/z_Documentation): each public-use file is a 10% equal-probability
sample of the private households enumerated in that Census, and all members of a drawn household are kept. NISR allows
analysis down to the sector for 2022 and down to the district for 2012. There is no statement for 2002.

For each of the 381 sectors outside Kigali and each wave the script computes
  counts   sampled households, persons, adults 16+, farm, services and tourism-industry workers (adults 16+)
  noise    sampling variance of (a) the services share of farm + services workers and (b) ln(services / farm),
           by linearisation with the household as the sampling unit and a finite population correction of 0.9
  signal   share of the variance between sectors that is NOT sampling noise,
           1 - mean(sampling variance) / variance across sectors  (reliability)
           and the same after removing catchment effects, distance bands, ln area and ln adults (the D1 regressors)
  cells    what the same counts would be one level down, dividing each sector by its number of cells (NISR 2022 map)

Checks: weighted services, farm and adult counts reproduce census_sector_work_per_adult.csv, used by the regressions.
Output: output/tables/regressions/sector_sample_size.csv and printed summary.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
for p in ("", "helpers", "micro-analysis"):
    sys.path.insert(0, str(ROOT / p))
import paths as P  # noqa: E402

PERSONS = P.NISR / "Census-PHC/3_Final/Census_pooled_person.dta"
COLS = ["census_year", "census_sector", "census_age", "census_weight", "census_household_id",
        "census_industry_isic3_2002", "census_isic_section_2012", "census_isic_section_2022"]
FPC = 0.9                 # 1 - sampling fraction
BANDS = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 25), (25, 30)]


def persons() -> pd.DataFrame:
    parts = []
    for c in pd.read_stata(PERSONS, columns=COLS, convert_categoricals=False, chunksize=400_000):
        c = c[(c.census_sector // 100 > 13)]            # districts 11-13 are Kigali City
        parts.append(c)
    d = pd.concat(parts, ignore_index=True)
    d.columns = [c.replace("census_", "") for c in d.columns]
    a = d.age >= 16
    div = d.industry_isic3_2002.where(d.industry_isic3_2002 < 999) // 10
    sec = d.isic_section_2012.where(d.year == 2012, d.isic_section_2022)
    w02 = d.year == 2002
    d["adult"] = a.astype(int)
    d["farm"] = (a & np.where(w02, div.isin([1, 2, 5]), sec == 1)).astype(int)
    d["serv"] = (a & np.where(w02, div.between(50, 99), sec.between(7, 21))).astype(int)
    d["tour"] = (a & np.where(w02, div.isin([55, 92]), sec.isin([9, 18]))).astype(int)
    return d


def by_sector(d: pd.DataFrame) -> pd.DataFrame:
    k = ["year", "sector"]
    h = d.groupby(k + ["household_id"], as_index=False)[["adult", "farm", "serv", "tour"]].sum()
    h["persons"] = d.groupby(k + ["household_id"]).size().to_numpy()
    g = h.groupby(k)
    out = g[["persons", "adult", "farm", "serv", "tour"]].sum()
    out["households"] = g.size()
    for c in ("adult", "farm", "serv"):
        out[f"w_{c}"] = (d[c] * d.weight).groupby([d.year, d.sector]).sum()
    t = h.merge(out[["farm", "serv"]].rename(columns=lambda c: c + "_t"), left_on=k, right_index=True)
    share = t.serv_t / (t.serv_t + t.farm_t)
    t["z_share"] = (t.serv - share * (t.serv + t.farm)) / (t.serv_t + t.farm_t)
    t["z_odds"] = t.serv / t.serv_t - t.farm / t.farm_t
    m = out.households
    for z in ("share", "odds"):                          # both influence terms sum to zero within a sector
        out[f"v_{z}"] = FPC * m / (m - 1) * (t[f"z_{z}"] ** 2).groupby([t.year, t.sector]).sum()
    out["share"], out["odds"] = out.serv / (out.serv + out.farm), np.log(out.serv / out.farm)
    return out.reset_index()


def residual(d: pd.DataFrame, y: str) -> np.ndarray:
    X = pd.get_dummies(d.cat, dtype=float)
    for lo, hi in BANDS:
        X[f"b{lo}"] = ((d.km >= lo) & (d.km < hi)).astype(float)
    X["area"], X["adults"] = d.log_area, d.log_adults
    X, v = X.to_numpy(), d[y].to_numpy()
    e = v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    return (e ** 2).sum() / (len(v) - np.linalg.matrix_rank(X))


def main():
    import census_park_regressions as C
    s = by_sector(persons())
    d = C.distance_panel().merge(s, left_on=["sid", "wave"], right_on=["sector", "year"],
                                 suffixes=("_panel", ""), validate="1:1")
    assert len(d) == 3 * 381
    for a, b in (("w_adult", "adults"), ("w_serv", "services"), ("w_farm", "farm_panel")):
        gap = (d[a] - d[b]).abs().max()
        print(f"check {a}: largest gap with the regression panel {gap:.3f}")
        assert gap < 1, a
    f = next((P.NISR / "geodata-nisr").glob("Cell_Boundary*.geojson"))
    cells = pd.Series([int(x["properties"]["sector_id"]) for x in json.load(open(f))["features"]]).value_counts()
    d["cells"] = d.sid.map(cells)
    d.drop(columns=[c for c in d if c.startswith(("C_", "km_", "b"))]).to_csv(
        P.TABLES_REG / "sector_sample_size.csv", index=False)

    for y, g in d.groupby("wave"):
        print(f"\n=== {y}  sectors {len(g)}, cells {g.cells.sum():.0f}")
        for c in ("households", "persons", "adult", "farm", "serv", "tour"):
            q = g[c]
            print(f"  {c:10s} min {q.min():6.0f}  p10 {q.quantile(.1):6.0f}  median {q.median():6.0f}  total {q.sum():9,.0f}"
                  f" | zero {int((q == 0).sum())}, under 30: {int((q < 30).sum())}"
                  f" | per cell median {(q / g.cells).median():.1f}")
        for v, u in (("share", 100), ("odds", 1)):
            sv = g[f"v_{v}"]
            for lab, mult in (("sector", 1), ("cell", g.cells)):
                n = (sv * mult).mean()
                print(f"  {v:6s}{lab:7s} median s.e. {u * np.sqrt(sv * mult).median():.3f}  s.d. across sectors {u * g[v].std():.3f}"
                      f"  reliability {1 - sv.mean() / g[v].var():.3f}  after controls {1 - sv.mean() / residual(g, v):.3f}"
                      f"  mean sampling var {n * u * u:.4f}")
        near = g[g.km < 5]
        print(f"  within 5 km: {len(near)} sectors, {near.cells.sum():.0f} cells, sampled adults {near.adult.sum():,}, "
              f"services {near.serv.sum():,}, farm {near.farm.sum():,}, tourism {near.tour.sum():,}")
        n10 = g[g.km < 10]
        print(f"  within 10 km: {len(n10)} sectors, {n10.cells.sum():.0f} cells, sampled adults {n10.adult.sum():,}")


if __name__ == "__main__":
    main()
