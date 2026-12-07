# Sector-level regressions run: specification, outcomes, controls

Last updated 2026-11-24. Results: Dropbox `output/tables/regressions/`.

## Common to every regression below

- **Park** = 1 if the sector borders a national park (`border` in `model_sector_cross.csv`): 62 of the 381 sectors outside Kigali City (Nyarugenge, Gasabo, Kicukiro dropped).
- **No ring** = the same regression dropping the 82 sectors that touch a park-adjacent sector without bordering a park (299 sectors left, 62 park-adjacent).
- **Estimation:** OLS on sector panels, unweighted (each sector-wave counts once), unless stated. Absorbed fixed effects as listed.
- **Standard errors:** clustered by district (27 clusters). p-values are wild cluster restricted bootstrap (Webb weights, 9,999 draws) unless stated.
- **No sector-level covariates are used anywhere.** Time-invariant sector characteristics are absorbed by the sector fixed effects; time-varying ones (population, urban share) are themselves outcomes of the programme, so they would be bad controls. The only control used is log adults, where stated.
- **Census waves:** 2002, 2012, 2022; base wave 2002. "Adults" = residents aged 16+ (Census-weighted) except in R5 and R7 (see there).
- **Worker definitions (industry of main work):** non-farm = every industry except agriculture, forestry and fishing; services = ISIC Rev. 4 sections G-U (Rev. 3 divisions 50-99 in 2002); tourism = accommodation and food plus arts, entertainment and recreation (Rev. 3 divisions 55, 92 in 2002); farm = agriculture, forestry and fishing. In 2022 farming counts as work only if mainly for the market, so farm (and anything that includes it) falls mechanically in 2022.

## Census sector-by-wave regressions

| # | Regression | Sample (N obs) | Outcome(s) | Terms | Controls and fixed effects |
|---|---|---|---|---|---|
| R1 | Gap in rates. y_st = a_s + g_t + b_2012 Park 1[2012] + b_2022 Park 1[2022] + e | 381 sectors x 3 waves (1,143); no ring 299 (897) | Workers per 100 adults: non-farm, services, tourism. Also log adults (as an outcome) | Park x 2012, Park x 2022 | None. Sector FE, wave FE |
| R2 | Migration, sector columns (cols 4-5 of the migration table) | 2012 and 2022 only (762); no ring 598 | Workers per 100 adults: non-farm, services, tourism | Park x 2022 (2012 is the base) | Col 4: none. Col 5: sector's in-mover share (% of adults whose previous residence was another district or abroad) x 2022. Sector FE, wave FE |
| R3 | Worker counts, controlling for population. y_st = a_s + g_t + sum_t b_t Park 1[t] + lam ln(adults_st) + e; spec 2 adds d_t Park (Share - 0.29) 1[t] | 1,143 (897 no ring); farm 2002-2012 only: 762 (598); farm all three waves: 1,143 | Number of workers (Census-weighted): non-farm, services, tourism, farm | Park x 2012, Park x 2022; spec 2 adds Park share x wave (park area / sector area, centred at its mean 0.29 among park-adjacent sectors) | ln(adults) with a free coefficient. Sector FE, wave FE |
| R4 | Within-wave level gap. y_st = g_t + sum_t b_t Park 1[t] + lam ln(adults_st) + e | 1,143 (897 no ring) | Number of workers: non-farm, services, tourism, farm | Park x each of 2002, 2012, 2022 (a level difference in that wave, not a change since 2002) | ln(adults). Spec A: wave FE only (no sector FE). Spec B: wave FE and district FE |
| R5 | Gap in rates by employment status (section `status` of `census_park_regressions.py`, retired) | 1,143 (897 no ring) | Workers per 100 adults by status of main work: wage employee, self-employed, family worker, other; and all workers. Uses the `sector-labour-status.csv` panel, whose adult count is 92-94% of the Census work panel's (age cutoff undocumented) | Park x 2012, Park x 2022 | None. Sector FE, wave FE |
| R6 | Logs, industry (section `logs` of `census_park_regressions.py`, retired). ln(y_st) = a_s + g_t + b_t Park 1[t] + lam ln(adults_st) + e | 1,143 (897 no ring); tourism drops sectors with no tourism workers in any wave | ln(number of workers): non-farm, services, farm (OLS, bootstrap p). Tourism: number of workers, Poisson regression with log link (cluster-robust normal p, not bootstrapped) | Park x 2012, Park x 2022 | ln(adults) free coefficient. Sector FE, wave FE |
| R7 | Logs, status | 1,143 (897 no ring); "other" 1,137 (894) | ln(number of workers) for wage and self-employed (OLS); number of workers for family and other (Poisson; other drops 2 sectors with zeros) | Park x 2012, Park x 2022 | ln(adults of the status panel) free coefficient. Sector FE, wave FE |

## Sector-by-year land and exposure regressions (sections `land`, `shift`, `opening` of `census_park_regressions.py`, retired)

| # | Regression | Sample (N obs) | Outcome(s) | Terms | Controls and fixed effects |
|---|---|---|---|---|---|
| R8 | Land use. y_st = a_s + g_t + sum_{t>2000} b_t Park 1[t] + e | 381 sectors x years 2000, 2010, 2020 (1,143). The five-year version adds 2005 and 2015 | Cropland share and built-up share of the sector's usable (non-park) land, in percentage points (GLAD land cover); ln(1 + built-up hectares) (GHSL) | Park x 2010, Park x 2020 (2000 base) | None. Sector FE, year FE |
| R9 | Tourism exposure, land panel. (A) y = a_s + g_t + beta E_s T_t; (B) y = a_s + g_t + sum_{t>2005} b_t E_s 1[t] | 361 sectors (Gishwati-Mukura dropped) x 2005, 2010, 2015, 2020 (1,444) | Same three land outcomes as R8 | E_s x T_t (A); E_s x year, 2005 base (B). E_s = the nearest park's share of three-park visits in 2005-2019 (Volcanoes 0.40, Akagera 0.46, Nyungwe 0.14), 0 for interior sectors; T_t = national park visits in 100,000s (0.24, 0.45, 0.73, 0.36) | None. Sector FE, year FE |
| R10 | Tourism exposure, Census waves. y = a_s + g_t + sum_t b_t E_s 1[t] | 361 sectors x 3 waves (1,083) | Workers per 100 adults: non-farm, services, tourism | E_s x 2012, E_s x 2022 | None. Sector FE, wave FE |
| R11 | Gishwati-Mukura opening, land panel (park created 2015). (A) y = a_s + g_t + b GM 1[t>2015]; (B) GM x year, 2010 base | 339 sectors (319 interior + 20 bordering Gishwati or Mukura) x 2000, 2005, 2010, 2015, 2020 (1,695) | Same three land outcomes as R8 | GM x post (post = 2020 only) (A); GM x each year except 2010 (B) | None. Sector FE, year FE |
| R12 | Gishwati-Mukura opening, Census | 339 sectors x 3 waves (1,017) | Workers per 100 adults: non-farm, services, tourism | GM x 2022 (2002 and 2012 are before the opening) | None. Sector FE, wave FE |

## Question-based regressions with geographic controls (section `questions` of `census_park_regressions.py`)

**Design:** the Census waves are repeated cross-sections, so each regression is a separate OLS for one wave. No sector fixed effects, no base year, no change-from-baseline terms, no reweighting. The core is log-log: ln(workers) on ln(adults). Output: `census_park_questions[_no_ring].csv` (every row carries its controls and fixed effects); tables in `micro-analysis/latex/sector_question_tables.pdf`, figures in `micro-analysis/latex/sector_figures.pdf` (`results-scripts/sector_figures.py`).

Controls X (z-scored over the 381 sectors): log area; log distance to trunk/primary road; log distance to Kigali; mean elevation; mean slope; mean rainfall (CHIRPS 1981-2002). Building footprints and grid length are not used (recent snapshots, partly outcomes). Every regression has column (1) without X and column (2) with X. Clustering by district (27); p-values are wild cluster bootstrap for OLS, cluster-robust normal for Poisson.

| # | Question and regression (one per wave) | Sample | Outcomes | Terms | Controls and fixed effects |
|---|---|---|---|---|---|
| Q1 | Labour mix of park-adjacent vs interior sectors. ln(workers_s) = a_district + b Park + lam ln(adults) [+ X g] | 381 sectors (299 no ring), per wave 2002, 2012, 2022 | ln workers: non-farm, services, farm (OLS); tourism workers (Poisson) | Park | (1) ln(adults); (2) ln(adults), X. District FE |
| Q2 | Distance to the nearest of four park gates. ln(workers_s) = a_nearest park + sum_k d_k 1[bin k] + lam ln(adults) + X g [+ b Park] | as Q1 | as Q1 | Bins of centroid-to-gate distance: under 10 km (17 sectors), 10-20 (43), 20-40 (125); 40 km+ omitted (196). (2) adds Park | ln(adults), X in both. Nearest-park FE (5) |
| Q3 | Exposure to park tourism. ln(workers_s) = a_district + b E_s + lam ln(adults) [+ X g] | 361 sectors (279 no ring), Gishwati-Mukura dropped, per wave | as Q1 | E_s = nearest park's share of three-park visits 2005-2019 (Volcanoes .40, Akagera .46, Nyungwe .14), 0 for other sectors | (1) ln(adults); (2) ln(adults), X. District FE |
| Q4 | Land use. y_s = a_district + b Park [+ X g] | 381 sectors (299 no ring), per land-cover year 2000, 2010, 2020 | Cropland share and built-up share of usable land (pp, GLAD); ln(1 + built-up ha) (GHSL) | Park | (1) none; (2) X. District FE |

## Distance to the park within its catchment (section `distance` of `census_park_regressions.py`)

**Catchments** (section `catchments` -> `analysis-panels/sector_park_catchment.csv`): every sector is assigned to the national park nearest its centroid; distance = centroid to that park's boundary (km). Parks are the national-park polygons of geodata.rw (Gishwati and Mukura merged into one park). Before 2015 Gishwati-Mukura was not a park, so for 2002 and 2012 its 95 sectors take the nearest of the other three parks (Nyungwe 46, Volcanoes 46, Akagera 3). 51 sectors touch a park; the older `border` flag (62) also counted 8 sectors touching only the former Gishwati Forest Reserve and 3 sectors 0.5-0.9 km from a park.

| # | Regression | Sample | Outcomes | Terms | Controls and fixed effects |
|---|---|---|---|---|---|
| Q5 | Per wave: ln Y_s = sum_p a_p C_ps + sum_p f_p(km_s) + b1 ln area_s + b2 ln adults_s + e_s. Pooled: adds wave FE, sector-waves stacked | 381 sectors per wave 2002, 2012, 2022; pooled 1,143 | ln services workers; ln farm workers; ln farm workers incl. estimated 2022 subsistence farmers (2022 and pooled) | Linear: C_p x km. Bands: C_p x 1[km in 0-5, 5-10, ..., 25-30]; 30 km+ omitted | ln adults 16+; ln total area (main, cols 1-4) or ln usable area = total minus park land (robustness, cols 5-8; total area includes park land, which inflates sectors touching a park). Catchment FE (+ wave FE pooled) |

| Q5 main | As Q5, total area, Gishwati-Mukura catchment dropped (active conflict; park only from 2015) | 286 sectors per wave; pooled 858 | Q5 outcomes plus gap = 100 x (farm - services) / workers with a stated industry (pp) | as Q5 | ln total area, ln adults 16+. Catchment FE (+ wave FE pooled) |
| Q6 | Gishwati-Mukura opening event study: Y_st = a_s + g_t + sum_b [d_b,2002 B_b 1[2002] + d_b,2022 B_b 1[2022]] + lam ln adults_st + e | 95 sectors of the Gishwati-Mukura catchment x 2002, 2012, 2022 (285); 12 district clusters | Q5 main outcomes | 5 km bands to the 2015 park x wave (30 km+ and 2012 omitted); linear km x wave | ln adults 16+. Sector FE, wave FE |

| M1 | Recent in-migration by distance (section `migrants`): as Q5 main with outcome M_s | 286 sectors per wave 2012, 2022; pooled 572 | M = recent in-migrants per 100 adults 16+: moved in from another district or abroad within 5 years (duration of residence <= 5); moves within a district missed | as Q5 | ln total area, ln adults 16+. Catchment FE (+ wave FE pooled) |
| M2 | Person level: 100 x 1[services]_is = d_s + sum_p th_p R_i C_p + sum_p sum_b l_pb R_i C_p B_b + X_i k + e | Adults 16+ in the 286 sectors, Census sample records: 369,298 (2012), 484,000 (2022) | Main work in services (non-workers = 0) | R = recent in-migrant; th_p = in-migrant minus others in 30 km+ sectors; l_pb = extra gap in band b | Age bands, female, education. Sector FE (pooled: sector x wave FE, controls x wave). Census weights |
| M3 | Gishwati-Mukura: M_st = a_s + g_t + sum_b d_b B_b 1[2022] + lam ln adults_st + e | 95 sectors x 2012, 2022 (190); 12 district clusters | M (2022 movers arrived 2017-22, after the opening; 2012 movers 2007-12) | Bands to the 2015 park x 2022; linear km x 2022 | ln adults 16+. Sector FE, wave FE |

Tables: main results and event study `micro-analysis/latex/sector_distance_main.pdf`; migration `micro-analysis/latex/sector_migration_tables.pdf` (results `census_park_migrants.csv`, sector rates `analysis-panels/sector_recent_inmigrants.csv`); robustness (all 381 sectors, total vs usable area) `micro-analysis/latex/sector_distance_tables.pdf`; results `census_park_distance.csv` (column `set`: no_gm = main, all = robustness), `census_park_gishwati_event.csv`.

**Retired:** the sector-FE change-from-baseline designs (R1-R7, R10, R12 above, and an earlier version of Q2/Q4 with Park x wave and a 2002/2000 base) are no longer used. R8, R9 and R11 (land panels) are likewise superseded by Q4 for descriptive purposes. The balancing-weights version was dropped with them.

**Main results (full sample, 2022, % difference in workers, park-adjacent vs interior, same district):** without geography, services -17%, non-farm -13%, tourism -32%, farm +29% (bootstrap p 0.003-0.027); with geography, all within +-10% and p > 0.5. Q2 shows no gradient in gate distance. Q3 exposure shows the same pattern as Q1. Q4: the built-up gap is negative without X and positive with X, but p > 0.15 in every year, and it is already present in 2000, so it is not a gain.

## Not sector-level but run on the same sectors

- **Person-level composition** (`census_park_regressions.py`, section person): 1,574,787 adults. Outcome = 100 if the adult's main work is in the group, else 0 (non-farm, services, tourism). Terms Park x 2012, Park x 2022. Sector FE, wave FE; each sector-wave weighted equally. Spec 2 controls (each x wave): age band (30-34 omitted), female, urban, household size (people in collective quarters set to 0 with their own dummy), education group (primary omitted), marital group (married omitted).
- **Migration, person columns** (cols 1-3): 1,186,909 adults, 2012 and 2022. Same person controls; col 3 adds a mover indicator x 2022.
- **Tourism-jobs lasso** (`tourism_jobs_lasso.py`): not re-run in this work.

## Not run

No-ring versions of R8-R12 and of the person-level lasso.

## Drivers of land rent and land-value proxies

| # | Regression | Sample | Outcome | Features | Method |
|---|---|---|---|---|---|
| L1 | Parcel rent within district (`district_land_regressions.py`, sections `parcels`, `rent_drivers`) | 6,714 rented parcels, EICV 2014, 27 districts outside Kigali, 1,019 enumeration areas | ln annual rent per ha, nominal RWF (trimmed 1st-99th pct) | Parcel: share cropped (base leased), log area, irrigated, erosion protection, urban. Household: head education, sex, age, size. Crop mix (harvest-value shares). Market access: ln(1 + minutes) to food market, public transport, all-weather road | OLS with district FE in four blocks, clustered by enumeration area, wild bootstrap; gradient boosting on district-demeaned rent, enumeration areas held out, grouped permutation importance. EICV withholds sector, cell and village codes, so park proximity is absorbed by the district FE and is not estimated here |
| L2 | Sector land-value proxies (`census_park_regressions.py`, section `landvalue`) | 381 sectors, 2022 | % renting households; housing index; built-up share of usable land 2020; ln GHSL built-up ha per km2 2020 | Touch park, log distance to park, log density, log distance to road and Kigali, log area, elevation, slope, rain, services share, secondary schooling, % households growing crops | OLS (district-clustered, wild bootstrap); random forest, districts held out, grouped permutation importance |

Tables: `micro-analysis/latex/rent_drivers_tables.pdf` (L1), `micro-analysis/latex/sector_landvalue_tables.pdf` (L2). The parcel file `analysis-panels/eicv_rent_parcels.csv` is rebuilt from the EICV parcel modules (2_Intermediate); its district means match the older `district-land-prices.csv` (correlation 0.99 by round).
