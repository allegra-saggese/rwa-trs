# Faber and Gaubert (2019) at sector level: which sectors sit near parks?

Last updated 2026-12-06.

- Code: `micro-analysis/faber_gaubert_sector.py`, sections `build`, `reg`, `tex`.
- Tables: `micro-analysis/latex/faber_gaubert_sector_tables.pdf` (FG1, FG1R, FG2; every coefficient, with N and the equation).
- Coefficients: Dropbox `output/tables/regressions/faber_gaubert_sector.csv`.
- Panel written by `build`: `analysis-panels/sector_fg_census_groups.csv`.
- Used in: the section "Extensions suggested by the evidence" of `QE-prospectus/model/TRS-model-migration-costs_2026-11-25.tex`.

## Decisions (Allegra, 2026-12-05)

- **The base model stays simple and closed form.** These regressions do not test it. They ask which extension the data call for.
- **Sector level only**, one cross-section per Census wave. No change-over-time terms, no 2020-21 data.
- **The Establishment Census is not used: it is not reliable enough for the analysis.** Two tables built on it (FG3, FG4) were removed from the script, the tables and the results file on 2026-12-05, with the two files `build` had written for them.
- **Sample size is the main limit of FG1.** See "Sample behind the near-park estimates" below.
- **"Other services", not "local services" (Allegra, 2026-12-06).** Tourism is defined by industry codes (ISIC I and R). The Census does not say who buys a service, and services outside those codes, such as transport and trade, can also sell to visitors. Tables and text use "tourism industries" and "other services".

## Why Faber and Gaubert

Their model has three sectors: tourism (sold to visitors), local non-traded services (bought by residents) and traded manufacturing. In Mexico, tourism raises local employment and population, and manufacturing rises with it. Our base model has two sectors (farming, services sold to tourists). The tables ask, for Rwanda:

1. Which sectors are larger near parks (FG1, FG1R)?
2. Do other sectors rise or fall with tourism work (FG2)?

Not possible at sector level: their spatial labour supply elasticity (population on real wages), since no source has wages by sector; and their tourist gravity equation, with four parks.

## Specifications

- **FG1** (Census, per wave, 381 sectors outside Kigali City):

  y^k_s = a_p(s) + sum_b d^k_b 1[km_s in b] + l1 ln area_s + l2 ln adults_s + e_s

  y^k = workers in group k per 100 adults 16+. Bands 0-5, ..., 25-30 km to the nearest park open at the time; 30 km and over omitted. Catchment fixed effects.
- **FG1R:** FG1 dropping one park catchment at a time. The table reports the 0-5 km coefficient; the rest are in the CSV.
- **FG2** (Census, per wave):

  y^k_s = a_d(s) + m^k T_s + l2 ln adults_s + X_s'g + e_s

  T = tourism workers per 100 adults. Column (1): X = log area. Column (2) adds log distance to road and to Kigali, elevation, slope, rainfall. District fixed effects.
- **All:** OLS, clustered by district (27), wild cluster restricted bootstrap p-values (Webb, 9,999 draws) for every coefficient.

## Definitions and cleaning

- **Groups** (industry of main work, ISIC Rev. 4 sections):
  - tourism: I + R;
  - other services: G-U minus tourism;
  - trade: G (part of other services);
  - manufacturing: C;
  - other industry: B, D-F;
  - farm: A. In 2022 farming counts as work only if mainly for the market.
- **Source of counts.** Adults, farm, services, tourism and non-farm come from `census_sector_work_per_adult.csv`, as in every other sector table. Manufacturing and trade are added from `extracts/census_sub.parquet`. The script asserts that the extract reproduces the panel's adults and tourism counts exactly.
- **Outcome in levels per 100 adults, not logs.** 72% of sectors have no tourism worker in the 2002 sample (3-4% in 2012 and 2022). Levels keep them.

## Sample behind the near-park estimates

N = 381 sectors and 27 district clusters in every Census regression. The 0-5 km coefficient rests on far less:

| Wave | Sectors within 5 km | by park (Akagera / Nyungwe / Volcanoes / Gishwati-Mukura) | Tourism workers in the 10% sample, within 5 km | by park |
|---|---|---|---|---|
| 2002 | 38 | 5 / 22 / 11 / - | about 15 | 2 / 6 / 7 / - |
| 2012 | 38 | 5 / 22 / 11 / - | about 210 | 39 / 60 / 109 / - |
| 2022 | 46 | 5 / 22 / 11 / 8 | about 240 | 44 / 71 / 83 / 39 |

- Sampled counts are the weighted counts divided by 10.
- The 2002 tourism coefficient is identified from about 15 people. Do not read it.
- Other services (about 1,050 sampled workers within 5 km in 2002, 2,800 in 2012, 6,300 in 2022) and farming are measured well; the limit there is 38 sectors, 22 of them at Nyungwe.
- The firmer fact is the national ratio: tourism is 0.4 workers per 100 adults and other services 9.4 (2022).

## Results (0-5 km band unless stated; bootstrap p in brackets)

**FG1, workers per 100 adults, 2002 / 2012 / 2022.**

| Group | 2002 | 2012 | 2022 | Mean of y (2012) |
|---|---|---|---|---|
| Tourism | +0.06 [0.002] | +0.17 [0.10] | +0.08 [0.29] | 0.45 |
| Other services | +1.40 [0.003] | +2.24 [0.03] | +0.80 [0.54] | 6.84 |
| Trade | +0.70 [0.000] | +1.31 [0.006] | +0.73 [0.12] | 2.11 |
| Manufacturing | +0.71 [0.02] | +1.00 [0.04] | +0.41 [0.11] | 1.59 |
| Other industry | +0.09 [0.27] | -0.53 [0.07] | -0.62 [0.09] | 2.21 |
| Farm | -9.52 [0.001] | -6.06 [0.08] | +2.08 [0.35] | 61.14 |

- In 2002 and 2012, sectors within 5 km of a park have more tourism, other services and manufacturing work and less farm work. In 2022 nothing differs.
- Tourism is small. The near-park difference in other services is 22 times the difference in tourism in 2002 and 13 times in 2012.

**FG1R, one catchment dropped.**
- Manufacturing depends on Nyungwe: without it the coefficient is -0.03 (2002), -0.25 (2012), -0.16 (2022).
- The 2012 farm gap also depends on Nyungwe (-1.27 without it).
- Other services and trade hold without Akagera and without Volcanoes in 2002; in 2012 other services loses significance without Akagera (+1.62, p 0.12) or Nyungwe (+1.30, p 0.42).

**FG2, extra workers per extra tourism worker, with geography, 2002 / 2012 / 2022.**

| Group | 2002 | 2012 | 2022 |
|---|---|---|---|
| Other services | +12.5 [0.000] | +7.1 [0.000] | +6.4 [0.006] |
| Trade | +3.8 [0.001] | +2.1 [0.000] | +1.7 [0.010] |
| Manufacturing | +0.6 [0.31] | +0.5 [0.003] | +0.5 [0.001] |
| Other industry | +1.2 [0.001] | +1.1 [0.000] | +0.9 [0.023] |
| Farm | -37.6 [0.000] | -12.8 [0.000] | -5.7 [0.004] |

Within districts, sectors with more tourism work have more of every non-farm group and less farming. These are correlations: towns have all of them.

## Reading

- **Most of the extra services work near parks is outside the tourism industry codes.** Whether those services are bought by residents (the Faber and Gaubert non-traded sector) or by visitors, the Census cannot say.
- **Traded non-farm work co-moves with tourism, weakly.** The near-park manufacturing premium is a Nyungwe feature, so it is not evidence of a tourism spillover.
- **Farming is the sector that is smaller where tourism work is larger** (FG2), which is the direction the base model predicts. Near parks this held in 2002 and 2012 only.

## Limits

- Cross-sections. Park proximity and tourism work are not shocks.
- Bands pool the parks. Within 5 km there are 5 sectors at Akagera, 11 at Volcanoes, 22 at Nyungwe (and 8 at Gishwati-Mukura in 2022). FG1R shows what one park carries.
- The Census is a 10% sample and records the main job only, so tourism counts per sector are small and noisy.
- 2022 farm work is market farming only.
- FG2's m is not a multiplier. It is an upper bound on one, since urban sectors have more of every non-farm group.
- 27 district clusters.
