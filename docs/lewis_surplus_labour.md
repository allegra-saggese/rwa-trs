# Lewis claim A: is there surplus labour on subsistence farms? (EICV, household level)

Last updated 2026-12-04. Code: `micro-analysis/lewis/lewis_surplus_labour.py` (sections `build`, `reg`, `tex`). Tables: `micro-analysis/latex/lewis_surplus_labour_tables.pdf` (T0 means; T1 per round with every coefficient; T2 production function; T3 samples; T4 off-farm work; T5 part-time profile; T6 off-farm controls; T7 who works off-farm). Coefficients: Dropbox `output/tables/regressions/lewis_surplus_labour.csv`. Extracts: `data/harmonized/extracts/eicv_lewis_households.parquet`, `eicv_lewis_persons.parquet` (members 16-64).

## Decisions (Allegra, 2026-12-04)

- **Not spatial.** Distance to parks plays no part. Households are compared within district (district FE as controls).
- **The question.** Do subsistence households with more working-age members produce or consume more, given their land? Any farm-level measure of production counts.
- **Demographic controls.** Use the household-level education, age and composition data the EICV provides.
- **Data.**
  - EICV5 (2016/17) is the main round; EICV4 (2013/14) replicates it.
  - The AHS and LFS were ruled out:
    - AHS 2017 has no land area.
    - AHS 2020 has no output.
    - AHS 2024 has no prices and no farm-specific labour.
    - The LFS has no output.

## Test

Logic follows Benjamin (1992). Hold cultivated land fixed. More working-age members raise family farm labour. If the farm MPL is zero:
- output does not rise with that labour;
- consumption per adult equivalent falls, since the same output is shared.

If the MPL is positive, output rises.

- **T1 (reduced forms):**

  Y_h = a_d + b ln N1664_h + l ln Land_h + Z_h'g + e_h

  Surplus labour predicts b > 0 for labour, b = 0 for output, and b < 0 for consumption per adult equivalent.
- **T2 (production function):**

  ln Q_h = a_d + aL ln Lfam_h + l ln Land_h + Z_h'g [+ k ln(1+Hired_h)] + e_h

  Estimated by OLS, and by 2SLS with ln N1664 instrumenting ln Lfam. Surplus labour means aL = 0.
- **T3:** T1's b across four samples.
- **T4:** off-farm work on the T1 right-hand side, all farm households.

Z_h:
- head female;
- head age and age²/100;
- head education (some primary, primary complete, post-primary; none is the omitted category);
- members aged 0-15 and 65+;
- mean years of schooling of members aged 16-64;
- share female among members aged 16-64;
- urban.

Estimation details: unweighted OLS; district FE; clustered by EICV sampling cluster (village), with 650-1,250 clusters. Wild bootstrap p-values (999 draws) for ln N and ln Land; the 2SLS p-values are conventional cluster-robust.

## Definitions and cleaning decisions

- **Universe.** Households outside Kigali City that cultivated land in the last 12 months and report a positive harvest value.
  - EICV5: 11,906 of 12,960 households.
  - EICV4: 12,323 of 13,056.
- **Samples.**
  - **All farm.**
  - **Farm work only:** no member has a non-farm job. Members may do farm wage work.
    - 4,200 households (EICV5); 3,913 (EICV4).
  - **Own farm only** (main, "subsistence"): no member has any job off the own farm (farm wage work counts as off-farm).
    - 1,582 households (EICV5); 1,577 (EICV4).
  - **Own farm, < 25% of harvest value sold:**
    - 923 households (EICV5); 888 (EICV4).
- **Most farm households are not pure subsistence.** 87% have someone working off the own farm, and 58% (EICV5) have someone in farm wage work. The own-farm-only group is selected:
  - Heads average age 60 (47 in all farm households).
  - Members aged 65+ average 0.52 per household.
  - A quarter of these households (399 in EICV5) have no member aged 16-64, so they drop out of the regressions (ln N is undefined).
  - They also cultivate more land: 73 ares, against 54.
- **Land.** Area of the parcels cultivated in the last 12 months, in ares.
  - EICV4 labels the variable "acres". The median parcel is 6 units, which would be 2.4 ha in acres: four times a typical Rwandan holding. So the unit must be ares.
- **Output Q.** The household's reported value of the entire harvest, summed over crops: large crops EICV5 `s7dq7` / EICV4 `s7dq11`; small crops `s7eq8` / `s7eq9`.
  - It is reported by non-sellers too.
  - For non-sellers, the implied value per kg (median 300 RWF) matches the median sale price of the same crop.
  - Livestock is excluded.
- **Q_large (check).** Large crops only, valued as kg harvested × the median sale price of the crop in the district. The crop's national median is used where a district has fewer than 10 sellers. This check does not use the household's own valuation.
- **Family labour Lfam.** Person-months in own-farm jobs, summed over all members: s6b status independent farmer or unpaid family farm worker, months in the job capped at 12.
- **Family hours Hfam.** Hours in the last 7 days in the same jobs.
  - A job not worked that week counts as 0 hours.
  - A job reporting more than 112 hours is set to missing.
  - Hfam is missing if any own-farm job worked that week has missing hours.
- **Off-farm job.** s6b status wage farm, wage non-farm, independent non-farm, non-farm unpaid, or non-farm cooperative member.
- **Hired labour.** s7g codes 5 (hired labour wages) and 14 (terracing wages).
- **Marketed share.**
  - Large crops: kg sold × price.
  - Small crops: amount received, annualised by its time unit and capped at that crop's harvest value.
  - The total is divided by Q and capped at 1.
- **Consumption.** NISR poverty-file aggregates, RWF/yr: own food consumption `exp16_2`, total consumption `cons1`, consumption per adult equivalent `cons1_ae`.
- **Schooling years.** From the highest class attained:
  - pre-primary or incomplete P1 = 0;
  - P1-P6 = 1-6;
  - post-primary and secondary 1-6 = 7-12;
  - university = 13-19;
  - never attended = 0.
- **EICV4 variable names differ.** The `ROUNDS` dict in the script maps them. Examples: months `s6bq6`; worked last 7 days `s6bq8`; cultivated `s7cq8`; crop code `s7dq2`.

## Results (own-farm-only sample; EICV5 / EICV4)

- **T1, family labour rises with household size.**
  - ln Lfam: b = 0.535 (0.038) / 0.550 (0.035).
  - ln Hfam: 0.51 / 0.45.
- **T1, output also rises.**
  - ln Q: b = 0.236 (0.064) / 0.277 (0.058).
  - ln Q_large: 0.230 / 0.270.
  - All p < 0.01.
- **T1, consumption.**
  - Own food consumption: +0.49 / +0.42.
  - Total consumption: +0.45 / +0.49.
  - Per adult equivalent: −0.24 / −0.17.
- **T2, family-labour output elasticity aL.**

  | | EICV5 | EICV4 |
  |---|---|---|
  | OLS | 0.34 | 0.38 |
  | 2SLS | 0.44 (0.12) | 0.49 (0.11) |
  | 2SLS + hired labour | 0.43 | 0.55 |

  First-stage F is 200-242. Median output per family person-month is about 13,000 RWF, so the implied MPL is about 5,600-7,400 RWF per person-month.
- **T3, the same pattern in every sample.**
  - ln Q: b is 0.16-0.34, positive in all samples.
  - ln C_ae: b is negative in all samples.
  - Labour elasticities are 0.52-0.61.
- **T4, off-farm work (all farm households).**
  - One log point more working-age members raises the probability that someone works off the own farm by 13 pp (mean 90).
  - It raises off-farm person-months by 0.75 log points.

## Reading for Lewis

- **MPL = 0 is rejected in both rounds and every sample.** Given land, extra family labour raises output. The output elasticity of family labour is about 0.45, against 0.3-0.4 for land.
- **Strong diminishing returns.** Output rises by roughly half as much as labour. Consumption per adult equivalent falls with household size, so larger households are poorer per head.
- **Larger households have more members working off the farm (T4), but per person the chance is flat or lower (T7).** The household-level pattern is a count effect, not a push; see the follow-up below.
- **Low but positive MPL.** That is a neoclassical dual economy with a low farm MPL, not a Lewis zero-MPL reserve. Whether the MPL is below the farm wage (Lewis's weaker condition) needs a wage comparison: farm daily wages from s6c are not yet used.

## Limits

- **Household size is not random.** Larger households may have better land quality, more wealth, or different stages of the life cycle. Demographic controls and district FE help, but this is Benjamin's identifying assumption, not an experiment.
- **The own-farm-only sample conditions on a labour choice.** It is old and land-rich. The all-farm and farm-work-only samples give the same signs.
- **Measurement.** Lfam is person-months, not full-time equivalents. Hours cover one week only and are seasonal.
- **Crop output only.** Livestock and processing are left out. Q is a self-reported valuation; the kg × price check gives the same elasticities.

## Follow-up (Allegra, 2026-12-04): schooling and sex controls, members working elsewhere, do the young leave?

**Questions.**
- Control for years of schooling and share female.
- A large share of households have someone working elsewhere: control for how those members interact with the farm.
- How much of that outside work is part-time?
- Do young people leave?

**Schooling and sex.** These were already in Z_h in every regression: mean years of schooling of members aged 16-64 and share female among members aged 16-64. T7 adds the person's own sex and own years of schooling.

**Sector-level migration.** It cannot be answered with EICV. The released files go down to cluster (village) only; NISR withholds sector, cell and village (EICV README). The Census has sector-level migration but no farm output.

**T5, part-time profile.** Persons 16-64 in farm households with an off-farm job: 18,174 (EICV5) / 18,870 (EICV4).
- 88% also work on the household's own farm, for 8-9 months of the year.
- The off-farm job is the main activity in the last 12 months for only 51% / 46%.
- 37% / 46% work off-farm all 12 months; 32% / 29% work off-farm fewer than 6 months.
- Hours, among those who worked off-farm in the last 7 days: median 24, and 66% worked under 35 hours.
- Farm wage workers are the most part-time: median 18 hours, 85% under 35 hours, 96% also farm their own land.
- 9% were away from the household at least a month for work.

So off-farm work is mostly a part-time activity alongside the own farm, not exit from it.

**T6, production function with off-farm controls.** All-farm and farm-work-only samples, 2SLS (ln N instrumenting ln Lfam). Controls: ln(1 + off-farm person-months), ln(1 + purchased non-labour inputs), ln(1 + hired labour).
- Lfam already counts the own-farm months of members who also work elsewhere.
- Without the controls, aL = 0.41 (all farm) and 0.32 (farm work only) in EICV5; 0.42 and 0.30 in EICV4.
- With them, aL = 0.52 and 0.43 in EICV5; 0.50 and 0.44 in EICV4. First-stage F 520-1,400.
- Off-farm months enter negatively (−0.06 to −0.13), consistent with time taken from the farm. Purchased inputs (+0.07-0.08) and hired labour (+0.05) enter positively.
- These controls are outcomes of household size, so they are a robustness check, not the main specification. They raise aL; MPL = 0 is rejected either way.

**T7, who works off the farm (person level, all farm households, 16-64).** N = 27,844 / 29,364 persons.
- **The individual chance of an off-farm job does not rise with household size.**
  - Persons 30-64: β = +0.7 (p 0.52) in EICV5; −2.8 (p 0.01) in EICV4.
  - Persons 16-29 (β + ψ): β = −9.7 / −8.9 per log point.
  - Young people in larger households are *less* likely to work off the farm.
- **Being away for work rises slightly with household size, equally for young and old.** +1.1 pp (p 0.03) / +2.6 pp (p < 0.001) per log point, against a mean of 6. The young × ln N term is −0.1 / −1.7.
- **This revises the reading of T4.** T4's household-level result (any member off-farm rises 13 pp per log point) is mostly a count effect: more members, each with about the same individual chance of working elsewhere. It is not a push of extra members off the farm. Per person, there is no push.
- **Limit.** Only current members are observed. Young adults who left the household for good, the clearest Lewis migrants, are not in the roster. Household-level exit cannot be measured from EICV cross-sections. EICV5 and EICV4 also have no household-member migration module.
