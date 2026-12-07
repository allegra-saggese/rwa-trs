# rwa-trs

Code for the Rwanda Tourism Revenue Sharing (TRS) project. The repository holds code only. All data,
results and figures exist in a local Dropbox folder `Rwanda - TRS`, and every script reads from and writes to
that folder. If you would like the full zip replication of the raw data storage, please contact the authors!
All data is publicly available from NISR unless other source is noted (i.e. Hansen data, etc). 

## 1. Set up (once per machine)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tell the code where the Dropbox folder is. Either set an environment variable:

```bash
export RWA_ROOT="/path/to/Dropbox/Rwanda - TRS"
```

or add your username and path to `ROOTS` in `paths.py`. Every folder the code uses is defined in
`paths.py` and nowhere else.

## 2. Run order

Run from the repository root. Each step only needs re-running when its inputs change.

| Step | Command | Builds |
|---|---|---|
| 1. Clean the surveys | `python NISR/master.py` and `python WB-Enterprise-Surveys/master.py` | cleaned survey files in each survey folder: `2_Intermediate/`, `3_Final/`, `4_Harmonized/` (about 1.5 hours) |
| 2. Build spatial, district and labour data | `python data-build/district_sources.py --all`, `python micro-analysis/district_survey_tables.py`, then `python micro-analysis/sector_cell_panels.py --all` | `data/harmonized/district/`, `data/harmonized/labour/`, the sector and cell panels in `data/geo-data/` |
| 3. Model panel | `python model/model_inputs.py --only model_panel` | `data/harmonized/model_*.csv` |
| 4. Sector panel | `python micro-analysis/sector_panel.py` | `data/harmonized/extracts/`, `data/harmonized/analysis-panels/` |
| 5. Land moments | `python model/model_inputs.py --only land_moments` | land-moment panels and tables |
| 6. Descriptives | `python results-scripts/sector_descriptives.py` | figures, maps, summary tables |
| 7. Sector regressions | `python micro-analysis/sector_regressions.py` | regression tables |
| 8. Paper tables | `python micro-analysis/paper_tables.py` | journal-format tables and the write-up in `output/latex/` |
| 9. Census analysis | `python micro-analysis/census.py` | census panels, housing / education / jobs / cohort results |
| 10. Forest analysis | `python micro-analysis/forest.py` | forest-loss event study and DiD (reads JRC rasters online) |
| 11. Figures | `python results-scripts/treatment_maps.py`, `python results-scripts/STEG_figures_script.py` | treatment maps, grant-appendix figures |
| 12. Park-adjacent sector regressions | `python micro-analysis/census_park_regressions.py [--drop-ring]` (retired designs: `--legacy`) | `output/tables/regressions/census_park_*.csv`; AER tables in `docs/latex/sector_*.pdf` |
| 13. Model tests | `python micro-analysis/model_tests.py` | reduced-form tests of the two-sector model, `docs/latex/model_tests_tables.pdf` |
| 14. Sector mechanisms (Faber and Gaubert) | `python micro-analysis/faber_gaubert_sector.py` | which sectors are larger near parks, `docs/latex/faber_gaubert_sector_tables.pdf` |
| 15. Lewis analysis | `python micro-analysis/lewis.py` | surplus labour, the farm-wage gap and labour supply (EICV, LFS, Census, SAS), `docs/latex/lewis_*.pdf` |
| 16. Sector figures | `python data-build/sector_work_type.py`, then `python results-scripts/sector_figures.py --tex` | 101 figures in `output/figures/sector/`; all of them with captions in `docs/latex/sector_figures.pdf` |

Each multi-part script runs all its sections in order. `--list` shows the sections, and `--only <name>`
runs one of them. `census.py`, `forest.py` and `lewis.py` are runners: each section runs one module of the
folder with the same name (`census/`, `forest/`, `lewis/`), and a module can also be run on its own.

Other scripts, run as needed:

- `results-scripts/public_data_figures.py --all` (public-data descriptive figures and maps)
- `results-scripts/district_summary.py --all` and `results-scripts/district_maps.py --all` (district-level descriptives)
- `micro-analysis/district_models.py --all` (district-year regressions)
- `data-build/district_park_exposure.py`, then `data-build/remerge_district_exposure.py` (district park exposure from the 62-sector border flag, written into the district panels)
- `micro-analysis/district_land_regressions.py` (land rents and values, `docs/latex/rent_drivers_tables.pdf`), `micro-analysis/district_ag_regressions.py` and `micro-analysis/district_ag_labour_regressions.py` (farm output and employment status), all at district level
- `micro-analysis/tourism_jobs_lasso.py` (who holds tourism jobs, Census 2012 and 2022)
- `helpers/slide_tables.py` (standalone slide versions of the AER tables, `docs/latex/slide_tables/`)
- `results-scripts/tourism_figures.py [--slides]` (visitor spending and arrivals, total and holiday)
- `results-scripts/census_urban_maps.py` (urban and rural shares of each sector's residents)
- `helpers/data_inventory.py` and `helpers/eicv7_variables.py` (variable lists)
- `data-build/earth_engine_forest_landcover.py` (needs an Earth Engine account)
- `data-build/geoportal_download.py` (downloads from the national geoportal)
- `results-scripts/make_tex_figures.py` (figures without captions for `STEG-Results.tex`)

The nightlights pipeline and its analysis (`Nighttime-Lights/`) are kept but not part of the main run.

## 3. Where things go (Dropbox `Rwanda - TRS`)

| Folder | Holds |
|---|---|
| `data/<source>/` | source data, one folder per source; nothing in the analysis writes here |
| `data/harmonized/` | everything built from the sources: panels, survey subsets, labour tables, the district panel (`district/`) |
| `analysis/nisr-public-data-analysis/` | regression results (`reg_*.csv`) |
| `output/figures/`, `output/maps/`, `output/tables/` | figures, maps, summary and regression tables. Sector figures: `output/figures/sector/` (one PDF per figure, named by type: `ranked_*`, `hist_*`, `scatter_*`, `trend_*`, `map_*`, ...). Regression results: `output/tables/regressions/` |
| `output/latex/` | write-ups of `paper_tables.py` (`.tex` and compiled `.pdf`). The AER tables and figure pages of the other scripts are versioned in the repository instead, in `docs/latex/` |
| `output/variable-lists/` | generated variable inventories |

Each data folder has its own `README.txt`.

## 4. Repository layout

| Folder | Holds |
|---|---|
| `paths.py` | every Dropbox path |
| `helpers/` | shared code: `aer_tex.py` (stars, coefficient cells, table environments and the document for every AER table), `slide_tables.py` (slide versions of those tables), regressions, treatment groups, survey cleaning, plot style, variable inventories |
| `NISR/`, `WB-Enterprise-Surveys/` | survey cleaning pipelines, one folder per survey |
| `data-build/` | non-survey sources: boundaries, rainfall, World Bank indicators, DHS, Earth Engine, geoportal; the district panel |
| `micro-analysis/` | reduced-form analysis: `sector_panel`, `sector_regressions`, `paper_tables`, `census` (with `census/`), `forest` (with `forest/`), `lewis` (with `lewis/`), `census_park_regressions` (all park-adjacent sector regressions and their tables), `model_tests`, `faber_gaubert_sector`, `tourism_jobs_lasso`, `district_models` and the `district_*_regressions`; and the panels they use: `sector_cell_panels`, `district_survey_tables` |
| `model/` | inputs of the 2x2 model |
| `results-scripts/` | figures, maps and descriptive tables: `sector_figures.py` (all park-adjacent sector figures), `sector_descriptives.py`, `public_data_figures.py`, ... (`STEG/` holds the grant-appendix modules) |
| `Nighttime-Lights/` | nightlights pipeline and analysis (not part of the main run) |
| `docs/` | notes (`.md`): cleaning decisions, data provenance, one note per analysis script (`lewis_*.md`, `census_park_regressions.md`, ...), earlier READMEs |
| `docs/latex/` | formatted output only, no analysis: the LaTeX (`.tex` and compiled `.pdf`) that the scripts write for AER tables (`*_tables`), figure pages (`figures/`) and one-table slides (`slide_tables/`). Folder set in `paths.py` (`REPO_LATEX`). `census_park_regressions_tables` and `district_regressions_tables` were assembled earlier and no current script rewrites them |

Run logs (`logs/`), LaTeX build files (`.aux`, `.log`) and the files each pipeline writes between steps stay on disk
and are not committed.
