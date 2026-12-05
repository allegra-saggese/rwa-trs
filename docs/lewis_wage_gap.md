# Farm MPL vs farm wage vs non-farm wage (EICV, RWF per day and hour)

Last updated 2026-12-05.

- Code: `micro-analysis/lewis_wage_gap.py`, with sections `build`, `reg` and `tex`. It uses the household extract and helpers from `lewis_surplus_labour.py`.
- Tables: `docs/lewis_wage_gap_tables.pdf`.
  - W1: production function in days and hours.
  - W1C: robustness to interview month and crop mix (one table per round).
  - W2: levels, ratios and the village test.
  - W3: wage gaps.
- Coefficients: Dropbox `output/tables/regressions/lewis_wage_gap.csv`.
- Extracts: `data/harmonized/extracts/eicv_lewis_wagejobs.parquet`, `eicv_lewis_famdays.parquet` and `eicv_lewis_cropmix.parquet` (interview month, crop-group shares).

## Decisions (Allegra, 2026-12-04)

- **LFS dropped.** It locates people only by district, so it is not used.
- **EICV wages used; non-farm business income skipped.**
- **Sectors, not space.** District fixed effects are controls only. There is no park or distance design here.
- **Goal:** put farm MPL, the farm wage and the non-farm wage in the same units, for three tests:
  - claim A, weak form (MPL below the farm wage);
  - claim B in earnings;
  - the gap behind claim D.

## Decisions (Allegra, 2026-12-05)

- **Interview-month fixed effects in the W1 baseline.** Days and hours per week come from the interview week, while Q and months are 12-month recalls, so weekly intensity is seasonal. Month FE absorb that.
- **Crop mix is a robustness check only.** Crop choice responds to household labour (a bad control).
- **Look within main-crop groups** (e.g. banana households) to see whether α differs by crop.

## Definitions and cleaning

- **Family farm labour in days, D_fam.** Sum over own-farm jobs of months × 4.33 × days per week.
  - Days per week come from the last 7 days when the job was worked that week.
  - Otherwise they are imputed with the round's median among own-farm jobs worked that week: 4 days and 17-18 hours. About 28% of own-farm jobs were not worked in the interview week.
  - Hours, H_fam, are built the same way.
- **MPL per day (per hour).** The 2SLS output elasticity α_X (W1) × Q_h / D_fam (or / H_fam).
  - α_X uses the same sample and unit, with ln N 16-64 as the instrument.
  - Samples: own farm only (SUBS) and all farm (FARM).
- **Wages.** The net cash wage of each wage job (status wage farm or wage non-farm), for persons aged 16-64 outside Kigali.
  - Conversion to a daily rate by pay unit:
    - day: as reported;
    - week: divided by days per week;
    - month: divided by 4.33 × days per week;
    - year: divided by months × 4.33 × days per week.
  - Days per week come from the last 7 days, or the median for that round and sector if the job was not worked that week.
  - Hourly wage = daily wage / (hours per week / days per week), for jobs worked that week only.
  - Daily wages are trimmed at the 1st and 99th percentiles within round. Counts:
    - 47,260 wage jobs in total;
    - 40,185 outside Kigali, aged 16-64, with a positive wage;
    - 39,498 after trimming.
- **Sector of the job,** by ISIC section:
  - agriculture: A;
  - industry and construction: B-F;
  - services: G-U, not split. Services include domestic workers (ISIC T, about a quarter of services wage jobs).
- **In-kind pay.** Converted the same way and added, in robustness columns only.
- **Interview month.** `s0q18m` (EICV5) / `s0q19m` (EICV4) from the household file. Every month is covered in both rounds (600-1,850 households per month).
- **Crop groups.** Each household's harvest value Q is split into:
  - banana (cooking, beer, fruit);
  - beans and other pulses (beans, fresh beans, peas, soybeans, groundnuts);
  - Irish potato;
  - sweet potato;
  - cassava (cooking, flour, leaves);
  - cereals (maize, fresh maize, sorghum, rice, wheat, millet);
  - coffee;
  - other (vegetables, fruit, yam, oilseeds). This is the omitted category.

  Main crop = the group with the largest share of Q. Farms are diversified: in banana-main households banana is about 40% of Q at the median.
- **Village test.** Each household's MPL per day against the median farm daily wage in its own EICV cluster (village). Only clusters with at least 3 farm wage jobs are used.
- **W3 fixed effects.** Household and person fixed effects are removed by within-demeaning, with singletons dropped. No degrees-of-freedom correction is made for them, because they are nested in clusters (as in Stata's xtreg).

## Results (EICV5 / EICV4)

- **W1, output elasticity of family labour (district and interview-month FE).**
  - In days: 0.48 / 0.48 (own farm only) and 0.40 / 0.41 (all farm).
  - In hours: 0.43 / 0.49 (own farm only) and 0.39 / 0.39 (all farm).
  - First-stage F: 74-146 (own farm only) and 595-907 (all farm).
- **W1C, robustness (all farm, days).**
  - α by specification:

    | | EICV5 | EICV4 |
    |---|---|---|
    | District FE only | 0.392 | 0.408 |
    | + month FE | 0.399 | 0.409 |
    | + crop shares | 0.386 | 0.398 |

  - α by main crop (EICV5 / EICV4):

    | Main crop | α | First-stage F |
    |---|---|---|
    | Banana | 0.68 / 0.40 | 99 / 164 |
    | Pulses | 0.39 / 0.47 | |
    | Sweet potato | 0.35 / 0.57 | |
    | Cereals | 0.44 / 0.31 | |
    | Cassava | 0.28 / 0.31 | |
    | Irish potato | 0.73 / 0.59 | 15 / 29 |
    | Other | 0.32 / 0.28 | |

  - Median MPL by main crop is 143-630 RWF/day, below the farm wage in every group.
- **W2, medians in RWF per day.**

  | | EICV5 | EICV4 |
  |---|---|---|
  | Farm average product, own farm only | 695 | 768 |
  | Farm MPL, own farm only | 334 | 369 |
  | Farm MPL, all farm | 228 | 249 |
  | Farm wage | 700 | 650 |
  | Services wage | 1,000 | 1,000 |
  | Industry and construction wage | 1,200 | 1,200 |

- **W2, per hour.**

  | | EICV5 | EICV4 |
  |---|---|---|
  | Farm MPL, own farm only | 61 | 72 |
  | Farm MPL, all farm | 46 | 47 |
  | Farm wage | 117 | 100 |
  | Services wage | 167 | 154 |
  | Industry and construction wage | 167 | 175 |

- **W2, ratios.**
  - Farm MPL / farm wage: 0.48 / 0.57 (own farm only); 0.33 / 0.38 (all farm).
  - Services wage / farm wage: 1.43 / 1.54.
  - Industry wage / farm wage: 1.71 / 1.85.
- **W2, village test.**
  - MPL is below the village farm wage for 76% / 74% of own-farm-only households and 86% / 84% of all farm households.
  - The median ratio of MPL to the village wage is 0.51 / 0.57 (own farm only) and 0.34 / 0.39 (all farm).
  - The **average** product is below the village farm wage for about half of households.
- **W3, wage gaps, log points against agricultural wage jobs.**

  | | Industry and construction | Services |
  |---|---|---|
  | District FE only | 0.65 / 0.66 | 0.42 / 0.41 |
  | + person controls | 0.54 / 0.52 | 0.22 / 0.19 |
  | Household FE | 0.48 / 0.46 | 0.07 / 0.09 |
  | Same person across sectors | 0.48 / 0.43 | 0.11 / 0.11 (2,846 / 2,614 persons) |
  | Per hour | 0.36 / 0.42 | 0.08 / 0.09 |
  | Daily, cash + in-kind | 0.53 / 0.49 | 0.42 / 0.37 |

  Domestic workers' room and board drive the in-kind row.

## Reading for Lewis

- **Claim A, weak form: supported.** The marginal product of family farm labour is about a third to a half of the farm wage, both per day and per hour. Most households have MPL below the wage in their own village. Households do not equate MPL with the market wage. Two readings fit this:
  - wage work is rationed, so family members cannot sell more labour at the going wage;
  - family labour is worth less than market labour.

  Lewis's assumption is that the traditional sector shares output, so family members earn the average product, not the marginal product. That fits: the average product per day (about 700) is close to the farm wage (650-700).
- **Claim B: the premium exists but is mostly in industry and construction.**
  - Industry and construction: about 0.45-0.5 log points (55-65%), even comparing the same person across sectors.
  - Services: 0.2 log points with controls, falling to about 0.1 within household or person and per hour. Most of the raw services gap is selection and longer hours.
- **Claim D, accounting gap.**
  - Moving one family farm day into a wage day gains about 700-1,000 RWF minus 230-370 RWF.
  - The services wage is about 2.7-3.0 times the own-farm MPL.
  - This is a static gap, not a measured productivity gain. It assumes the job is available at that wage.

## Limits

- **MPL may be understated.**
  - Q is crops only: no livestock, and it is the household's own valuation.
  - Days count every own-farm job-month at that week's (or the median) intensity, and much farm work is part-day.
  - The hourly comparison (MPL about 40-70% of the farm wage) addresses intensity, but hours also come from one week only.
- **Crop-specific α is imprecise.**
  - Main-crop samples are 600-3,800 households.
  - Irish potato has a weak first stage.
  - Banana α differs across rounds (0.68 vs 0.40).
  - So the crop splits support "α is not driven by crop mix," not crop-specific labour returns.
- **The production function's identifying assumption is unchanged:** household size is as good as random, given land and Z.
- **Wages are for wage jobs only.** Most farm work is unpaid family work, and farm wage workers are a selected group.
- **Nominal RWF in each survey.** Compare ratios across rounds, not levels.
