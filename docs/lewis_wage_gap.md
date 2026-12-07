# Farm MPL vs farm wage vs non-farm wage (EICV, RWF per day and hour)

Last updated 2026-12-05.

- Code: `micro-analysis/lewis/lewis_wage_gap.py`, with sections `build`, `reg` and `tex`. It uses the household extract and helpers from `lewis_surplus_labour.py`.
- Tables: `micro-analysis/latex/lewis_wage_gap_tables.pdf`.
  - W1: production function in days and hours.
  - W1C: robustness to interview month and crop mix (one table per round).
  - W1T: translog production function (coefficients and Cobb-Douglas test), then a continuation table with the elasticity and MPL by labour-intensity quintile. Split in two on 2026-12-05 because the single table overflowed the page.
  - W2: levels in constant 2017 RWF, ratios and the village test.
  - W2D, W2A: why output per family farm day is lower in EICV5 than in EICV4 (household and ratio-of-means decompositions).
  - W3: wage gaps.
  - W4: annual earnings split into rate, days and months; logs and levels, district and household FE; medians with a Shapley split.
  - W5: contract type by sector (descriptive and regressions).
  - W6: rationing within the household (farm-wage members vs their own farm's MPL).
- Coefficients: Dropbox `output/tables/regressions/lewis_wage_gap.csv`; W2D/W2A in `lewis_wage_gap_rounds.csv` (sections `landcrops`, `rounds`).
- Extracts: `data/harmonized/extracts/eicv_lewis_wagejobs.parquet` (now with contract type, tax deducted and annual earnings), `eicv_lewis_famdays.parquet`, `eicv_lewis_cropmix.parquet` (interview month, crop-group shares) `eicv_lewis_persondays.parquet` (each person's own-farm days and hours per year) and `eicv_lewis_landcrops.parquet` (parcels cultivated; large-crop kg and kg at fixed EICV5 prices).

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
- **Use the wage data more (later the same day).**
  - W4: decompose annual earnings by sector, in logs *and* levels. Logs give an exact additive split; levels are what a household earns.
  - W5: contract type by sector.
  - W6: within-household rationing test.
  - Schooling and gender by sector: not requested, not built.
- **W2 levels in real terms** (to see whether the fall in values between rounds is nominal). Tried US dollars first; settled on constant 2017 RWF, deflated with the Rwandan CPI, so the two rounds sit side by side in real terms. The dollar table was removed.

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
- **Constant 2017 RWF (Table W2 levels).** value_2017RWF = value_nominal × CPI_2017 / CPI_year.
  - Rwandan CPI, annual average (World Bank WDI `FP.CPI.TOTL`, 2010 = 100, retrieved 2026-12-05): 123.236 in 2014, 146.629 in 2017. EICV4 values × 1.190; EICV5 unchanged.
  - EICV4 is dated 2014 and EICV5 2017, the years fieldwork ended.
  - Base 2017 because EICV5 is the main round: its W2 values then match the nominal RWF used in W1 and W3-W6.
  - Only the W2 levels are deflated. W3-W6 stay in nominal RWF of each survey; the coefficients CSV keeps nominal W2 values.
  - Constants `CPI`, `CPI_YEAR`, `DEFL` in the script.
  - Dollars dropped: current dollars (each round at its own exchange rate) do not compare across rounds, and constant dollars only rescale real RWF.
- **W2D/W2A decomposition (2026-12-05).** Same households as W2 (EICV5 1,172 / EICV4 1,224 own farm only; 11,168 / 11,707 all farm), rounds pooled, constant 2017 RWF.
  - Household version (W2D): one regression per component, Y_h = a + δ EICV5_h (+ district and interview-month FE and Z_h). Components of ln(Q/D): ln Land, ln parcels, ln parcel size, ln(Q/Land), ln person-months L, ln days per week D/4.33L. On one sample the δ's add up exactly. Weights households equally (geometric means).
  - Ratio-of-means version (W2A): ln of round means, Δln(Q̄/D̄) = Δln Land̄ + Δln(Q̄/Land̄) − Δln L̄ − Δln(D̄/4.33L̄). Weights households by their output, land or days.
  - Parcels: count of parcels with `cultivated` = 1 in s7c. Parcel size distributions match across rounds (median 5.9 vs 6.0 ares), so there is no unit change; households list fewer parcels in EICV5 (3.3 vs 4.0 per cultivating household).
  - Price vs quantity: large crops with codes 1-12 (rice, maize, sorghum, wheat, millet, potato, soybean, groundnut, bean, pea, sunflower, coffee; same codes and labels in both rounds). Q_fixed = kg × EICV5 national median sale price per kg (sellers). Banana, cassava and sweet potato are small crops recorded by value only, so they are not in the check.
- **Annual earnings of a job, E = w × d × 4.33 × m** (W4-W6).
  - w: daily cash wage; d: days per week (as above); m: months worked in the last 12.
  - m = 0 is set to 0.5, so ln m is defined; such jobs were worked for under a month. 595 of 20,074 wage jobs in EICV5 (3%), 58 of 19,424 in EICV4. The EICV5 count is ten times EICV4's, so treat EICV5 month-level results for short spells with care.
  - In logs, ln E = ln w + ln d + ln m + ln 4.33 exactly, so on one sample the sector coefficients for w, d and m sum to the coefficient for E.
  - In levels there is no additive split. The medians table uses a **Shapley split**: switch each component (w, d, m) from the agricultural median to the sector median, in each of the 6 orders, and average each component's contribution. The three parts sum to the gap in 4.33 × w × d × m evaluated at the medians, which is not the gap in median E.
- **W4 sample.** Wage jobs with non-missing person controls: 20,072 / 19,424. Household-FE columns keep households with at least two wage jobs: 16,394 jobs in 6,052 households / 15,480 in 5,656.
- **Contract type** (`s6cq16`, both rounds):
  - daily worker: code 5;
  - temporary, casual or seasonal: codes 2, 3, 4, 6 (fixed term, casual, seasonal, other);
  - permanent: code 1.
  - Tax deducted from pay (`s6cq22`) exists in EICV4 only; reported in the W5 note.
- **W6 sample.** All-farm households (as in W1) with at least one member aged 16-64 holding an agricultural wage job: 6,773 households, 10,890 members / 6,389, 9,949.
  - Member's wage: median daily (hourly) wage over the member's agricultural wage jobs; the household comparison takes the median over its farm-wage members.
  - Household MPL per day (hour): α̂ × Q_h / D_fam (H_fam), with α̂ from W1, all farm, days (hours).
  - Own-farm days per year of the member: from the persons extract (months × 4.33 × days per week in own-farm jobs).
  - "Own-farm days × (wage − MPL)": what the member would gain per year by moving own-farm days to wage days at the going wage, valuing what those days add on the farm at the household's MPL.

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
- **W1T, translog (days, district and month FE).** The labour elasticity varies across households: $\hat e_h=\beta_D+\beta_{DD}\tilde d_h+\beta_{DL}\tilde l_h$.
  - **Own farm only:** Cobb-Douglas is not rejected (p = 0.87 / 0.62). The elasticity is flat at about 0.47-0.49 at the median.
  - **All farm:** Cobb-Douglas is rejected (p = 0.003 / 0.036). β_DD is +0.35 / +0.33, so the elasticity rises with labour, from about 0.24 in the least labour-intensive quintile to about 0.60 in the most.
  - The bottom quintile has e ≤ 0 for 21-29% of households. That quintile is mostly households that farm little and work off-farm.
  - **MPL still falls with days per are.**
    - All farm: from about 190-310 RWF/day to 130-160 RWF/day.
    - Own farm only: from 750-840 RWF/day to 150 RWF/day.
  - **Share of households with MPL below the farm wage:**
    - own farm only: 43% in the least labour-intensive quintile, 95-98% in the most;
    - all farm: 80-82% to 96-97%.
  - The weak form of claim A is strongest where labour per are is highest, as Lewis predicts. The most land-abundant fifth of own-farm-only households have MPL at or above the wage.
  - **Median MPL:** 322 / 367 (own farm only) and 203 / 237 (all farm), close to the Cobb-Douglas values.
  - **First-stage F:** 34-53 for the linear term and 3-12 for the squared term in own farm only (weak); 61-330 in all farm.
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

### W2 across rounds: real changes (EICV4 → EICV5, medians per day, 2017 RWF)

| | EICV4 | EICV5 | Real change | Nominal change |
|---|---|---|---|---|
| Farm APL, own farm only | 913 | 695 | −23.9% | −9.5% |
| Farm MPL, own farm only | 439 | 334 | −23.9% | −9.5% |
| Farm APL, all farm | 724 | 570 | −21.3% | −6.4% |
| Farm MPL, all farm | 296 | 228 | −23.0% | −8.4% |
| Wage, agriculture | 773 | 700 | −9.5% | +7.7% |
| Wage, industry and construction | 1,428 | 1,200 | −16.0% | 0 |
| Wage, services | 1,190 | 1,000 | −16.0% | 0 |

The fall in farm APL and MPL is already in nominal RWF, so it is not inflation; in real terms it is larger.

**W2D/W2A: what is behind the fall** (δ, EICV5 − EICV4, log points; own farm only / all farm, no controls):

| Component | Household (W2D) | Ratio of means (W2A) |
|---|---|---|
| Output per family day ln(Q/D) | −0.245 / −0.245 | −0.228 / −0.281 |
| Harvest value ln Q | −0.348 / −0.376 | −0.297 / −0.351 |
| · Area cultivated | −0.294 / −0.290 | +0.078 / −0.020 |
| ·· Parcels | −0.220 / −0.190 | −0.214 / −0.195 |
| ·· Area per parcel | −0.074 / −0.100 | +0.292 / +0.175 |
| · Harvest value per are | −0.054 / −0.086 | −0.376 / −0.332 |
| Family farm days ln D | −0.103 / −0.131 | −0.069 / −0.070 |
| · Person-months | −0.094 / −0.137 | −0.070 / −0.094 |
| · Days per week | −0.010 / +0.006 | 0.000 / +0.024 |

Price vs quantity (large-crop households, W2D panel B, no controls): harvest value −0.330 / −0.362; large crops at own-round prices −0.174 / −0.248; at fixed EICV5 prices −0.153 / −0.234.

- Output per family day falls because harvest value falls about three times as much as family days. Days per week do not change; the labour fall is fewer person-months.
- Both weightings agree that households list about 20% fewer parcels. They disagree on land vs yield: the typical household cultivates less land (equal weights), but total land per household is unchanged, with larger parcels, and output per are falls (ratio of means). So the split between land and yield depends on weighting; the fall in harvest value does not.
- Roughly half to two-thirds of the real fall in harvest value is physical quantity (large crops at fixed prices); the rest is lower crop prices relative to the CPI or lower self-valuation.
- Not settled here: whether the parcel count reflects real consolidation (land-use consolidation policy) or how parcels were listed, and whether 2016/17 was a bad season (the 2016 drought hit Eastern Province). A district or province split would test the second; it is a spatial cut, so it was not run. Wage medians sit on round numbers (1,000, 1,200 RWF) and do not move nominally, so they fall in real terms. Ratios of MPL to wages within a round (W2) are unaffected by the currency.

### W4: annual earnings by sector, rate × days × months (agriculture omitted)

Y_j = α_g(j) + β_I IND_j + β_S SERV_j + X_j'κ + ε_j; X = female, age bands, years of schooling, urban (absorbed under household FE).

| Logs, EICV5 / EICV4 | ln E | ln w | ln d | ln m |
|---|---|---|---|---|
| Industry, district FE | 0.236 / 0.300 | 0.536 / 0.522 | 0.220 / 0.226 | −0.520 / −0.448 |
| Services, district FE | 0.792 / 0.617 | 0.224 / 0.194 | 0.498 / 0.501 | 0.069 / −0.079 |
| Industry, household FE | 0.169 / 0.196 | 0.484 / 0.455 | 0.211 / 0.209 | −0.526 / −0.468 |
| Services, household FE | 0.458 / 0.297 | 0.070 / 0.088 | 0.447 / 0.424 | −0.059 / −0.215 |

- **Levels** (E in '000 RWF/yr; agricultural mean 69). District FE: industry +31 / +42, services +161 / +124. Household FE: +20 / +29 and +54 / +36.
- **Medians (EICV5).** Agriculture 700 RWF × 3 days × 6 months; industry 1,200 × 4 × 3; services 1,000 × 6 × 8. Median E: 52,000, 65,000, 120,000.
- **Shapley split of the gap to agriculture** in 4.33 w d m at the medians (EICV5; EICV4 similar):
  - industry +7,800 = rate +33,600, days +18,000, months −43,800;
  - services +153,400 = rate +41,600, days +78,000, months +33,800.
- **Reading.** Industry pays the highest daily rate, but its jobs are short (median 3 months), so the annual gap is small. The services annual premium is mostly days and months; within household its rate gap is 0.07-0.09.

### W5: contract type

- **Composition (EICV5).** Daily workers are 97.5% of agricultural wage jobs and 91% of industry jobs; 51% of services jobs are permanent (42% EICV4).
- **Regressions** (EICV5 / EICV4; omitted: daily worker, agriculture; district FE unless stated):
  - Permanent vs daily, ln w with sector: −0.146 / −0.178. Within household: −0.440 / −0.446. Permanent jobs are mostly paid monthly, so the daily rate is monthly pay over about 26 days.
  - Permanent, ln E: +0.774 / +0.698. Levels: +202,000 / +183,000 RWF per year.
  - Daily workers only, ln w: industry +0.570 / +0.550, services +0.342 / +0.309.
  - With contract controls, ln E: services +0.438 / +0.366 (against 0.792 / 0.617 in W4). Contract type accounts for about half the services annual premium.

### W6: rationing within the household

| | EICV5 | EICV4 |
|---|---|---|
| Households / members in farm wage work | 6,773 / 10,890 | 6,389 / 9,949 |
| Member's farm daily wage, median | 700 | 612 |
| Household MPL per day, median | 190 | 202 |
| MPL below member's wage: households per day / members per hour (%) | 90.8 / 86.5 | 90.2 / 87.5 |
| Average product below member's wage (%) | 65.3 | 62.5 |
| Members also on own farm (%) | 95.7 | 95.8 |
| Own-farm days per year, median | 104 | 139 |
| Farm wage days per year, median | 78 | 78 |
| Own-farm days × (wage − MPL), median RWF/yr | 51,374 | 51,118 |

Within the same household, farm-wage members earn 3-3.7 times their farm's MPL per day, yet spend 104-139 days a year on the own farm. If they could sell those days at the going wage they would gain about 51,000 RWF a year, roughly the annual earnings of the median agricultural wage job (52,000). EICV has no question on wanting more work, so this is consistent with rationing, not proof of it.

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
  - W6 puts a number on it within the household: about 51,000 RWF a year per farm-wage member, if own-farm days could be sold at the going wage.
- **Rationing (W6).** 90% of farm-wage members earn more per day than their own farm's MPL, and 96% still work the own farm. Households do not shift days until MPL equals the wage, which fits wage work being rationed (or costly in ways not observed).
- **Claim B in annual earnings (W4, W5).** The non-farm annual premium is mostly intensity, not the daily rate. Industry's high rate comes with short spells; services' premium comes from full-week, longer and often permanent jobs. For Lewis, the modern sector's attraction is steady work as much as a higher wage.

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
- **Prices.** W2 levels are in constant 2017 RWF (national CPI). The CPI is a consumer basket; farm-gate crop prices may have moved differently, so the real fall in harvest value per day is approximate. W3-W6 are nominal RWF of each survey: compare their ratios across rounds, not their levels.

## Questions, results and slides

Each regression answers one question. "Slide" marks what to show; the rest is backup.

| Lewis claim | Question | Evidence (table) | Slide? |
|---|---|---|---|
| A, strong form (MPL = 0) | Given land, do households with more working-age members produce more? | T1 reduced form, ln Q on ln N (`lewis_surplus_labour`); T2 2SLS α ≈ 0.45 | **Yes**: T2 α with CI; MPL = 0 rejected |
| A, strong form | Is that driven by season or crop mix? | W1 (month FE), W1C (crop shares, main crop) | Backup: one line, "α stable at 0.39-0.41" |
| A, strong form | Is the elasticity constant, or does it fall where labour is abundant? | W1T translog: Cobb-Douglas test, e and MPL by days-per-are quintile | **Yes**: MPL by quintile vs farm wage (bar chart) |
| A, weak form (MPL < wage) | Is farm MPL below the farm wage, per day and per hour? | W2 levels and ratios; village test | **Yes**: MPL vs farm, services and industry wage (bar chart); "76-86% below village wage" |
| Sharing rule | Do family members earn the average rather than the marginal product? | W2: APL ≈ farm wage | **Yes**, same chart: APL bar |
| Consumption (Benjamin) | Do larger households share fixed output? | T1: C per adult equivalent falls with N | Backup |
| B (modern premium) | Do non-farm jobs pay more than farm jobs, for the same person? | W3 (district, household and person FE; hourly) | **Yes**: industry +0.45-0.5 log points; services about +0.1 within person |
| C (elastic supply) | Do extra members in big households move off the farm? | T4 (household level), T7 (person level) | **Yes**: T7, "no push per person"; T5 part-time profile as context |
| D (reallocation gain) | How much is gained by moving one farm day to a wage day? | W2 gap: wage − MPL | **Yes**: one number, about 700-1,000 − 230-370 RWF/day |
| B, annual | Is the non-farm premium in the rate or in days and months? | W4 (logs and levels, Shapley split) | **Yes**: Shapley bar, rate vs days vs months |
| B, contract | Do permanent jobs explain the services premium? | W5 | Backup: "contract type is half the services annual premium" |
| A weak / rationing | Do farm-wage members keep working the own farm at MPL below their wage? | W6 | **Yes**: 90% MPL < own wage; 104-139 own-farm days |
| Who are subsistence households? | Descriptive | T0 and T5; figures F1-F6 | **Yes**: 2-3 figures |
