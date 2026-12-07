# Crop output against the share of adults who farm, 2017-2024

Last updated 2026-12-05. Code: `micro-analysis/lewis/ag_output_trend.py` (sections `published`, `series`). Series: `micro-analysis/latex/ag_output_trend.csv`. Parsed published table: Dropbox `data/harmonized/analysis-panels/sas_published_production.csv`. Used on the QE slide "Output continues to grow, indicating excess labor".

## Question

As work moves out of farming, does national crop output fall, hold or grow?

## Sources and decisions

- **Output: NISR published totals, not the microdata.** Seasonal Agricultural Survey annual reports, Table 0, "Production for major crops (MT)", national, by season.
  - Five reports are held (2019, 2020, 2021, 2022, 2024). Each prints three years, so together they cover 2017-2024.
  - NISR's estimator is yield times harvested area by district.
  - Where two reports print the same cell and differ, the latest report is kept. Two cells were revised: 2019 B fruits (29,002 to 23,315) and 2020 C beans (2,782 to 2,780).
  - The reports are read with `pdftotext -layout` (poppler). The parsed table is saved, so later use does not need poppler.
- **Why not the microdata.** Summing plot production times plot weight in `SAS_pooled_plotcrop.dta` gives 47-50% of the published total in 2017-2018, 90-91% in 2019-2021 and 98-101% in 2022-2024. The 2017-2018 plot weights come from the screening file and do not reproduce the published level. The microdata sum is a cross-check only.
- **Two aggregates.**
  - Tonnes: sum of the 15 major crop lines, seasons A + B + C. Bananas, cassava and sweet potato are 63% of tonnes in 2024.
  - Fixed-price index, 2017 = 100: quantities valued at one price per crop. The price is the median farm-gate selling price per kg in the survey microdata, 2018-2022 pooled. Bananas enter by type, so there are 17 items.
- **Farm labour: Labour Force Survey**, ages 16-64, outside Kigali City, weighted, all interviews of the year.
  - Market farming: employed, main job in ISIC section A. Split by status in employment in the main job:
    - Farm wage worker: employee or paid apprentice.
    - Market farmer: employer, own-account worker, cooperative member or contributing family worker.
  - Subsistence: NISR subsistence foodstuff producer flag and not employed.
  - 2019 has no subsistence flag.
- **Cropland:** GLAD land cover, 381 sectors outside Kigali City, 2000-2020. A different period from the output series.

## Results

| Year | Tonnes (million) | Tonnes, 2017 = 100 | Fixed prices, 2017 = 100 | Market farming, % | Subsistence only, % | All farming, % |
|---|---|---|---|---|---|---|
| 2017 | 6.54 | 100.0 | 100.0 | 22.2 | 34.6 | 56.8 |
| 2018 | 6.82 | 104.4 | 104.2 | 21.9 | 32.1 | 54.0 |
| 2019 | 7.12 | 108.9 | 108.6 | 20.5 | . | . |
| 2020 | 7.30 | 111.7 | 108.2 | 22.7 | 32.9 | 55.6 |
| 2021 | 7.73 | 118.3 | 115.6 | 24.4 | 25.7 | 50.1 |
| 2022 | 7.80 | 119.4 | 115.2 | 25.0 | 24.0 | 48.9 |
| 2023 | 7.79 | 119.2 | 114.6 | 25.9 | 24.4 | 50.3 |
| 2024 | 8.12 | 124.3 | 120.0 | 25.6 | 23.8 | 49.5 |

- Output rose 24.3% in tonnes and 20.0% at fixed prices from 2017 to 2024.
- The share of adults who farm fell from 56.8% to 49.5%. Subsistence-only producers fell from 34.6% to 23.8%, while market farming rose from 22.2% to 25.6%.
- **Headcounts (thousand adults 16-64 outside Kigali City).**

  | Year | Adults | Market farming | Subsistence only | All farming |
  |---|---|---|---|---|
  | 2017 | 5,226 | 1,161 | 1,810 | 2,971 |
  | 2018 | 5,364 | 1,176 | 1,724 | 2,899 |
  | 2019 | 5,501 | 1,128 | . | . |
  | 2020 | 5,732 | 1,303 | 1,886 | 3,189 |
  | 2021 | 6,030 | 1,473 | 1,551 | 3,024 |
  | 2022 | 6,191 | 1,545 | 1,485 | 3,030 |
  | 2023 | 6,274 | 1,624 | 1,530 | 3,154 |
  | 2024 | 6,427 | 1,647 | 1,532 | 3,178 |

  - The number of adults who farm rose 7.0% from 2017 to 2024 (2.97 to 3.18 million), because the adult population grew 23.0%.
  - Subsistence-only producers fell 15.4% (1.81 to 1.53 million). Market farming rose 41.8% (1.16 to 1.65 million).
  - Within market farming, farm wage workers rose 38.7% (958,000 to 1,329,000, from 18.3% to 20.7% of adults). Own-account and family market farmers rose 56.2% (203,000 to 318,000, from 3.9% to 4.9%). Wage workers are 81-82% of market farming in both years.
  - These three groups, in numbers and shares, are the QE annex slide "who counts as farming".
  - Output per farming adult rose 16% in tonnes (2.20 to 2.56 tonnes) and about 12% at fixed prices.
- Cropland rose from 619,000 to 707,000 hectares between 2000 and 2020 (+14.3%), from 30.0% to 34.4% of usable land.

## Limits

- **The share fell, the headcount did not.** Farming fell as a share of adults, but the number of adults who farm rose 7%. Labour did not leave farming in absolute terms. What fell in number is subsistence-only production.
- **Headcounts rest on the survey weights.** Within a year the weights sum to the resident population over all rounds together (13.1 million in 2022, against 13.2 million in the 2022 Census).
- **Aggregate, not causal.** Output can grow as labour leaves for reasons other than surplus labour: more cropland, more inputs, a shift toward market farming, or weather. The household production function gives a labour elasticity of about 0.45 and rejects a zero marginal product (`lewis_surplus_labour.md`). The aggregate series is consistent with a low marginal product. It does not show a zero one.
- **Part of the fall in subsistence is reclassification.** Market farming rose as subsistence fell, so some producers moved between the two farm categories and did not leave farming.
- **Crop coverage.** The 15 major lines exclude coffee, tea and fodder.
- **One inconsistency in the source.** In 2019 season B the three banana types sum to 17,278 tonnes more than the banana total the report prints. The tonnes series uses the printed total. The index uses the types.
- **Geography differs.** Output is national. The farm shares exclude Kigali City.
