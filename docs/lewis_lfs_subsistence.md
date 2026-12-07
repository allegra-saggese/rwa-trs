# Services workers vs subsistence producers, and where migrants work (LFS, individual level)

Last updated 2026-12-04. Code: `micro-analysis/lewis/lewis_lfs_subsistence.py` (sections `build`, `reg`, `tex`). Tables: `micro-analysis/latex/lewis_lfs_subsistence_tables.pdf` (T1, T1 components, T2 by sample, T3, T4). Coefficients: Dropbox `output/tables/regressions/lewis_lfs_subsistence.csv`. Extract: `data/harmonized/extracts/lfs_lewis_persons.parquet`.

## Decisions (Allegra, 2026-12-04)

- **LFS without spatial markers.** Individuals are compared directly. District × year fixed effects are controls, not the source of variation.
- **Main years 2022-2025; robustness on every year with data.** Two caveats about what that means in practice:
  - The housing questions exist only in 2017 and 2021-2023, so the main housing sample is 2022-2023.
  - 2018-2020 have neither outcome. 2019 also has no subsistence flag.
- **Two groups compared: services vs subsistence.** Services is not split into sub-categories. Subsistence means own-use food producers with no market job.
- **Migration added.** Do migrants work in services or in farming? And does the services gap differ for migrants?

## Definitions

- **Sample:** ages 16-64, outside Kigali City (districts 11-13).
- **Groups** (mutually exclusive):
  - SERV: employed, main job ISIC G-U, any status in employment.
  - SUBS: NISR subsistence foodstuff producer and not employed.
  - MFARM: employed, main job ISIC A.
  - OTHER: everyone else (industry and construction, unemployed, out of the labour force).
- **Outcomes.** These are household-level. Subsistence producers have no earnings by definition, so no earnings outcome can be compared.
  - **H, the housing index (0-100):** the mean of four components.
    - Brick, block or stone wall; same rule as the Census.
    - Improved floor; same rule as the Census.
    - Improved water; same rule as the Census, with bottled water counted as improved.
    - Toilet with a slab or flush. **This differs from the Census**, whose component is sole household use; the LFS does not ask about sharing. The component is almost useless: 98% of both groups have one.
  - **E (0/100):** the main lighting source is grid or distributor electricity. 2017-2023 code 1; 2024-25 codes 1-2. Generators and solar count as 0.
- **Migration** (mutually exclusive):
  - Recent: NISR flag `lfs_recent_migration`. Checked: every flagged person reports 0-5 years since the move and a previous district different from the current one.
  - Lifetime: not recent, born in another district or abroad.
  - Native: not recent, born in the current district.
  - Migration is not asked in 2017 or 2020. Birth district comes from `lfs_district_of_birth_2017_2025`, or `_2024` for 2024.

## Cleaning decisions

- **Repeat interviews.** The LFS revisits households 2-4 times a year: 61-83% of person records are repeats. One interview is kept per person and year, the first visit (lowest quarter). 2022 has no quarter variable, so the first record in file order is kept. This takes 274,427 interviews to 170,582 persons.
- **Household outcomes** come from the household's first visit in that year.
- **Unweighted regressions**, as in the Census tables. T2 shares use LFS weights.
- **Clustering** is by PSU, with PSUs indexed by year. There are 898-3,893 clusters. The wild bootstrap uses 999 draws: with this many clusters it agrees with conventional inference.

## Results

- **T1, services vs subsistence, with X and district × year fixed effects.**
  - H: +6.95 points in 2022-23 (SE 0.48), against a subsistence mean of 69.8. +7.60 over all years.
  - E: +13.0 pp in 2022-25 (SE 0.70), against a subsistence mean of 39.6. +14.3 over all years.
  - Components (2022-23): floor +21.5, wall +5.2, water +1.2 (p 0.15), toilet 0.0 (98% have one).
- **T2, where migrants work (weighted, 2022-25).**
  - Recent migrants: 32.2% services, 19.5% market farming, 15.4% subsistence.
  - Natives: 14.7% services, 26.0% market farming, 25.8% subsistence.
  - Lifetime migrants sit in between.
- **T3, linear probability models with X and district × year fixed effects (2022-25).** Compared with natives:
  - Recent migrants are +9.3 pp more likely to be in services, −4.5 pp in subsistence, −1.6 pp in market farming.
  - Lifetime migrants: +0.7 pp in services, −2.0 pp in subsistence, +1.4 pp in market farming.
  - All years give the same picture.
- **T4, the gap by migrant status.**
  - Services–subsistence gap for natives: H +6.3, E +10.7.
  - Larger for recent migrants: H +4.0 (p 0.002), E +13.3 (p < 0.001).
  - Not larger for lifetime migrants.

## Reading for Lewis

- There is a services premium over subsistence in household living standards, conditional on age, education, sex and urban residence. That fits claim B (a premium exists). It is not a test of elastic supply.
- Migrants, recent ones especially, go disproportionately into services. Natives in services show a smaller premium than recent migrants in services. This bears on the concern that migration fills services jobs: within districts, recent movers are a large part of services employment growth.
- The larger premium for migrants is consistent with selection: movers have unobserved skill or capital, or moved into better-off places within a district.

## Limits

- The outcomes are household-level, not the worker's own income. Services workers may live in households that also farm.
- Selection on unobservables. The comparison is between people, not within the same person.
- Electricity is strongly urban. Urban status is controlled for, but within-district location is not observed.
- The LFS H is not the Census H: the toilet component differs and has no variation.
