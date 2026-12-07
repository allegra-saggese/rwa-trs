# Lewis claim C: is labour supply to the modern sector elastic?

Last updated 2026-12-04. Code: `micro-analysis/lewis/lewis_labour_supply.py` (sections `panel`, `reg`). Table: `micro-analysis/latex/lewis_labour_supply_tables.pdf`. Coefficients: Dropbox `output/tables/regressions/lewis_labour_supply.csv`.

## Question

Lewis (1954) predicts that when demand for modern-sector labour rises, modern employment rises and the modern wage stays flat, because the traditional sector holds a reserve of labour at a fixed wage. A neoclassical market predicts that both rise. The test asks which pattern district labour markets show when park-tourism demand moves.

## Design

- **Data:** harmonised Labour Force Survey (`4_Harmonized/H_LFS_person.dta`), 2017-2025. The 27 districts outside Kigali City; adults 16+. The district is the finest level at which the LFS records place, and the only level at which we see wages and employment together.
- **Demand shifter:** Z_dt = sum_p E_pd ln V_pt, for p in Volcanoes, Akagera and Nyungwe.
  - E_pd is the share of the district's **2012** Census population living in sectors adjacent to park p, taken from `district-park-exposure-border.csv`. 2012 is used because it predates the sample.
  - V_pt is the park's visitor count, from `park_visitors_by_park.csv` (ends 2023).
  - 12 districts have exposure. Gishwati-Mukura has no visitor series, so it gets no exposure.
- **Employment:** ln N_gdt = a_d + g_t + b_N Z_dt + l ln adults_dt. N is LFS-weighted workers by the industry of their main job.
- **Wage:** ln w_idt = a_d + g_t + b_w Z_dt + X_i k. Run at person level on employees aged 16-64 with positive `lfs_monthly_cash_income`. X = sex, age band, education.
- **psi = b_w / b_N** for services: the inverse elasticity of labour supply to services. psi = 0 under Lewis. Its interval comes from a pairs cluster bootstrap over districts (999 draws).
- **Panels:** (A) park-specific visits, 2017-2023; (B) three-park exposure x national visits, 2017-2025; (C) as A without 2020-21, so identification comes from differential park growth only.

## Cleaning decisions

- **Wage variable.** `lfs_monthly_cash_income` (NISR derived) is the only earnings concept that is consistent across waves. It is missing in 2019 and 2021, so wage regressions use 2017, 2018, 2020, 2022, 2023 (and 2024-25 in panel B).
  - `lfs_earnings_amount_rwf` covers 2017 and 2021-23 but has no consistent time unit, so it was not used.
  - Monthly income mixes the daily wage with days worked. An hourly wage is not possible because usual hours are missing in 2020.
- **Trimming.** Wages are trimmed at the 1st and 99th percentile within each year. This drops 1,447 of 77,531 employees.
- **Employment definition.** LFS employment follows the ILO 2013 definition throughout, so own-use subsistence farming is **not** employment. "Farm workers" therefore means market-oriented farming. A switch between subsistence and market farming shows up as a change in farm employment.
- **Kigali City is dropped**, as in the Census sector work.

## Results (wild-bootstrap p in brackets)

| | Services emp | Tourism emp | Farm emp | Services wage | Farm wage |
|---|---|---|---|---|---|
| A. 2017-2023 | +0.09 [0.65] | +1.02 [0.28] | **-0.63 [0.001]** | -0.37 [0.13] | +0.11 [0.06] |
| B. 2017-2025 | +0.23 [0.29] | +1.08 [0.19] | **-0.57 [0.003]** | -0.24 [0.43] | +0.12 [0.35] |
| C. no COVID | -0.02 [0.98] | -0.35 [0.86] | -0.77 [0.24] | -0.06 [0.80] | **+0.51 [0.01]** |

Scale: Z fell by 0.29 in the average exposed district from 2019 to 2020.

What the results say:

1. **No detectable services employment response.** b_N is small and imprecise in every panel. More than a third of the bootstrap draws have b_N <= 0. As a result psi is **not identified**: its 90% intervals run from about -9 to +10. The data cannot separate Lewis from a neoclassical supply curve on this margin.
2. **Farm employment moves against tourism.** In the raw means, farm workers per 100 adults in exposed districts jumped from 21.2 to 26.1 between 2019 and 2020, while interior districts stayed flat (18.5 to 18.4). When tourism collapsed, people went back into market farming.
3. **The farm wage moves with tourism.** It is +0.11 in panel A and +0.51 without the COVID years. More tourism demand goes with a *higher* agricultural wage. This is a direct contradiction of the Lewis assumption that the traditional wage is fixed (claim A). Treat it as suggestive: 12 exposed districts, and farm employees are casual market labourers, not the subsistence farm household.
4. **Tourism wages are noisy.** Each year has only 64-267 tourism employees across 27 districts. The panel C tourism wage coefficient (-2.6) should not be read.

## Limits

- The demand shock is identified mainly from COVID. COVID also hit exposed districts through channels other than park visits (border closures at Rubavu and Rusizi, lockdown intensity).
- 27 clusters and 12 exposed districts. Exposure is a population share, not gate-level visitor flows; this needs the RDB data.
- Monthly cash income is not a daily wage. Employees are a selected minority of workers.

## Next

See the Census-based review of claims A-D (same date) for designs at sector and individual level.

## Status (2026-12-04)

Superseded. Allegra ruled out (i) district-level tests and (ii) COVID 2020 as a reverse tourism shock: the theory does not say a collapse mirrors growth. The Census cross-section version is in `docs/lewis_census_cross.md`. This script and its table are kept for reference only.
