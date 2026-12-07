# Lewis claim C in the Census cross-sections

Last updated 2026-12-04. Code: `micro-analysis/lewis/lewis_census_cross.py` (sections `build`, `reg`, `tex`). Tables: `micro-analysis/latex/lewis_census_cross_tables.pdf` (D1, D2, S, S-FE, and an appendix with every control coefficient). Coefficients: Dropbox `output/tables/regressions/lewis_census_cross.csv`. Extract: `data/harmonized/extracts/census_lewis_persons.parquet`.

## Decisions (Allegra, 2026-12-04)

- **No district-level tests.** Tests run at Census person or sector level. The district LFS test (`lewis_labour_supply.py`) is kept only as a reference.
- **No COVID.** The 2020 tourism collapse is not a valid reverse shock: the theory does not say a collapse produces a mirror image of growth. Each Census wave is used as its own cross-section.
- **Wage stand-in.** The Census has no wage in any wave, so the stand-in is a household housing index H (0-100), the mean of four indicators: brick, block or stone wall; improved floor; improved water; private toilet. Same codes as `micro-analysis/census/bar_chart_housing.py`, without the modern-roof indicator.
- **Distance uses the parks open at each Census** (Allegra, 2026-12-04). In 2002 and 2012, the nearest of the three parks open then: Volcanoes, Akagera, Nyungwe. In 2022, the nearest of four, adding Gishwati-Mukura (opened 2015). The 95 sectors nearer to Gishwati-Mukura switch catchment and distance in 2022 only (46 from Nyungwe, 46 from Volcanoes, 3 Gicumbi sectors more than 57 km from any park). No sectors are dropped.
- **Demand measures:**
  - 5 km distance bands to the nearest park within its catchment (tables D1 and D2);
  - the sector's services share of farm + services workers (table S).

## Specifications

- **D1** (sector, all 381 sectors outside Kigali in every wave; catchment and distance specific to each wave, as above):

  Y_s = a_p(s) + sum_b d_b 1[km_s in b] + l1 ln area_s + l2 ln adults_s + e_s

  Y is ln services workers or the services share (pp). Bands are pooled across parks; the main distance tables use bands specific to each park.
- **D2** (person, same 381 sectors):

  H_i = a_p(s) + b S_i + sum_b d_b B_bs + sum_b th_b S_i B_bs + X_i'g + e_i
- **S** (person, all 381 sectors outside Kigali):

  H_i = a_d(s) + b S_i + k Sh_s + th S_i Sh_s + X_i'g + e_i

  Sh_s is centred at the wave's sector mean and measured per 10 pp.
- **Common to D2 and S:**
  - Sample: ages 16-64; main work farm (ISIC A) or services (G-U). Industry and construction are left out.
  - X_i = female, urban, age bands, education group.
  - OLS on Census sample records, unweighted. 2002 and 2012 are flat 10% samples; 2022 weights run 8.7-19.
  - Clustered by district; wild cluster restricted bootstrap p-values.

## Cleaning decisions

- **Missing housing.** H is missing if any of its four components is missing. This drops 1.9%, 0.3% and 1.0% of households (2002, 2012, 2022). People in collective quarters have no household record and drop out.
- **Sector services share.** Sh_s is computed from all workers aged 16+ in the sector, not only the 16-64 regression sample.
- **2022 farm workers.** In 2022 farming counts as work only if it is mainly for the market. The 2022 farm group is therefore market farmers, and the services share of workers jumps to 29% (12% in 2012). Comparisons of 2022 with earlier waves mix this definition change with real change.
- **Gishwati-Mukura sectors kept.** An earlier version copied the main sample of `section_distance` and dropped the 95 Gishwati-Mukura-catchment sectors in every wave (286 sectors). There is no reason to drop them: before 2015 they are genuinely far from any tourism park, and from 2015 Gishwati-Mukura is a park. All 381 sectors are now used, with distance to the parks open at each Census.

## Results (full tables in the PDF)

- **Quantity (D1).** Sectors within 0-5 km of a park have more services workers in 2002 and 2012: +0.31 (p 0.003) and +0.24 (p 0.03) log points; services share +4.1 pp (p 0.002) and +5.2 pp (p 0.02). Nothing in 2022 (+0.06, p 0.62; share -0.05 pp). Gishwati-Mukura enters the 2022 catchment set with very few tourists, which may dilute the 2022 gradient; the 2022 farm definition break also changes the share.
- **Wage proxy by distance (D2).**
  - Services workers live in better housing than farm workers: +17.5, +11.8 and +11.5 points beyond 30 km.
  - The gap is *smaller* near parks: 0-5 km -5.8 (p 0.03), -3.7 (p 0.10), -4.6 (p 0.004); 10-15 km -9.0, -3.8, -3.4.
  - So in 2002 and 2012 the bands with more services work have a smaller premium, not a larger one. Housing is also lower for everyone near parks (0-5 km -9.5, -8.3, -3.0).
- **Wage proxy by services share (S).**
  - Housing rises with the sector's services share for everyone: +2.7, +1.3, +1.1 per 10 pp.
  - The services-farm gap does not change with the share: th = -1.0 (p 0.33), -0.6 (p 0.40), +0.35 (p 0.29) per 10 pp.
  - This is the pattern Lewis claim C predicts: a flat premium as the modern sector grows.
- **S-FE (sector fixed effects instead of district; added 2026-12-04).**

  H_i = a_s + b S_i + th S_i Sh_s + X_i'g + e_i

  Sh_s is absorbed by the sector fixed effect, so k is not identified. b is the services-farm gap among workers in the same sector at the wave's mean services share: 13.6, 10.0, 8.9. th = +0.78 (p 0.26), +0.07 (p 0.90), +0.36 (p 0.22). The flat premium holds within sectors.

## Limits

- H is a household measure. It is not the worker's own earnings, and it adjusts slowly.
- The cross-sectional premium mixes the real gap with selection on unobservables; only observables are controlled for.
- Sector services share is an outcome, not a shock.
- The 2022 definition break for farm work.
- 27 district clusters.

## Native / migrant split (added 2026-12-04, Allegra's request)

**Question.** Are the extra services workers near parks locals leaving farming (Lewis), or in-migrants (spatial equilibrium)?

**Migrant status, 2012 and 2022, adults 16+.** 2002 is left out because previous residence is recorded in the pre-2006 districts.
- Recent: moved in from another district or abroad within 5 years, using `C.recent_mover`. Moves within a district are missed.
- Lifetime: not recent, born in another district or abroad.
- Native: not recent, born in the current district.
- Shares: natives 79.0 / 75.9%, lifetime 13.3 / 15.8%, recent 7.7 / 8.3% (2012 / 2022).

**Specifications.**
- **D1-M:** the D1 right-hand side, with sector outcomes per 100 adults 16+ (Census-weighted):
  - services workers, in total and split into natives, lifetime migrants and recent migrants;
  - recent in-migrants, any activity;
  - the native services share.
- **D2-M:** D2 run separately within each migrant group.
- **R:** D2 and S with ln adults_s added. This is a bad-control robustness check only.

**Results.**
- **The near-park services gradient is native.**
  - 2012, 0-5 km: natives +1.45 per 100 adults (p 0.015), lifetime +0.58 (p 0.06), recent +0.38 (p 0.27). Recent in-migrants overall +0.09 (p 0.95). Native services share +5.2 pp (p 0.016).
  - 2022: natives +1.24 at 0-5 km (p 0.045) and +0.95 at 5-10 km (p 0.036). Migrant terms are zero or negative.
- **The premium is smaller near parks in every group**, and more so for migrants. At 0-5 km:
  - natives −2.4 (p 0.22) and −3.4 (p 0.016);
  - lifetime −4.9 and −4.8;
  - recent −10.3 and −7.3 (2012 / 2022).
- **Controlling for ln adults changes nothing.** In S, θ is −1.01, −0.61 and +0.35, all p > 0.28.

**Reading.** Near-park services work is filled by locals moving out of farming, not by in-migration. For natives the premium is flat or smaller near parks. This is the local-reallocation pattern Lewis predicts.
