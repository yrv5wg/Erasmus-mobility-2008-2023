# Erasmus+ Mobility 2008–2023: Institution-Level Node and Edge Database

![Code: MIT](https://img.shields.io/badge/code-MIT-blue) ![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-green) ![Python 3.12](https://img.shields.io/badge/python-3.12-blue) [![DOI](https://img.shields.io/badge/DOI-10.6084%2Fm9.figshare.35305951-blue)](https://doi.org/10.6084/m9.figshare.35305951)

An institution-level network database of Erasmus mobility in Europe, 2008–2023, and the code that builds it.
Every mobility is an **edge** between two **nodes** (higher-education institutions, or a place when the institution is unknown). Every node carries geography
(NUTS3 region, coordinates), institutional attributes (ETER) and regional and country context (Eurostat, World Bank, Hofstede).

It combines Erasmus+ KA1 and KA2 mobilities 2014–2023 with the Erasmus LLP mobilities 2008–2013.

**Data (Figshare):** https://doi.org/10.6084/m9.figshare.35305951

## Authors (creators)

| | |
|---|---|
| **Dénes Kiss** (corresponding author) | Faculty of Business and Economics, University of Pannonia, Veszprém, Hungary · kiss.denes@gtk.uni-pannon.hu |
| **Zsolt Tibor Kosztyán** | Faculty of Business and Economics, University of Pannonia, Veszprém, Hungary · kosztyan.zsolt@gtk.uni-pannon.hu |

A Data Descriptor for this dataset is in preparation. Citation: see `CITATION.cff` and the section *How to cite* below.

## What is in the database

The deliverable is four files, in Parquet format:

| File | Content | Size |
|---|---|---|
| `nodes_final_v2.parquet` | one row per node and year (2014–2023) | 45,910 rows × 83 columns (4,591 nodes × 10 years) |
| `edges_full_final_v2.parquet` | one row per mobility record | 8,291,723 rows × 26 columns |
| `data_dictionary_final_v2.parquet` | every column of both tables: type, meaning, source | |
| `README_final_v2.txt` | release notes | |

The edge table combines two sources:

| Source | Years | Rows |
|---|---|---|
| Erasmus+ KA1 and KA2 mobility data (European Commission) | 2014–2023 | 6,934,945 |
| Erasmus LLP legacy mobilities (students and staff) | 2008–2013 | 1,356,778 |

The release folder also holds a student-only view of the edges (6,699,733 rows). The node panel covers 2014–2023; legacy edges (2008–2013) connect to the same nodes.

**Location confidence.** Each edge endpoint has a confidence tier, `A`, `B`, `B_ambig` or `C`, that states how securely the endpoint is placed:
`A` is a located place or a unique institution match, `B` is located with a documented caveat (country-level fallback, a conflict between location estimates, a border reassignment),
`B_ambig` is an ETER match with more than one candidate, and `C` is only known at country level or not located. The data dictionary lists all flag columns.

**Nothing is dropped.** Excluded records are marked with flag columns. Where a value was corrected, the earlier value is kept in a `_v1`, `_pre_override`, `_pre_signoff` or `_pre_*` column.

## Where the data come from

| Layer | Source |
|---|---|
| Mobility records | Erasmus+ KA1 and KA2 mobility data (European Commission); Erasmus LLP student and staff mobility files 2008–2013 |
| Institutions | ETER, the European Tertiary Education Register (export id 1761480185883) |
| Place coordinates | GeoNames; NUTS 2021 regions (Eurostat GISCO, 1:1M) |
| Regional context | Eurostat: population and GDP (NUTS3, NUTS2, country), crime (NUTS2); UK population via Nomis / ONS code lookup |
| Country context | World Bank GDP; Hofstede 6 cultural dimensions (2015) |

Contains data from GeoNames (https://www.geonames.org), licensed under CC BY 4.0.
ArcGIS values are not used as data anywhere in this database.

## Repository content

| Path | Purpose |
|---|---|
| `notebooks/` | **The three build notebooks. Start here.** |
| `run_stack.ipynb`, `run.py` | Optional runner: checks inputs and runs the reconciliation gates from a notebook or the command line |
| `erasmus_repro/` | Python package behind the runner: input checks, gates, network guard |
| `pipeline/` | `inputs.yaml` (every input file, its source and which notebook needs it), `stages.yaml` (the stage list) |
| `provenance/` | The original working notebooks the three clean notebooks were derived from. Kept unchanged as the record |
| `tools/` | `compare_releases.py` compares two releases table by table; `build_clean_notebooks.py` regenerates `notebooks/` from `provenance/` |
| `tests/` | `pytest` tests: notebook fidelity to the originals, preflight cells, tier rule |
| `requirements.txt`, `environment.yml`, `config.example.yaml` | Python environment (Python 3.12, pandas 3, pyarrow) and example configuration |
| `CITATION.cff` | Citation metadata |

The input files (raw downloads, the previous release files, the legacy files) and the released database are deposited on Figshare: https://doi.org/10.6084/m9.figshare.35305951.

## Rebuilding the database

The build runs in three notebooks in `notebooks/`, in this order. Each starts with a **preflight cell** that checks every file it needs before anything runs.

| Notebook | Builds |
|---|---|
| `01_build_v1_database.ipynb` | raw KA1/KA2 → place keys → GeoNames → endpoint resolution → ETER matching → nodes and edges v1 |
| `02_build_v3_and_release_v1.ipynb` | World Bank and Hofstede supplements, ETER sign-off, node fills v3.1–v3.9, consolidated release v1 |
| `03_legacy_2008_2013_and_release_v2.ipynb` | legacy crosswalk, legacy edges, 180 new ETER nodes, release v2, four-file deliverable |

### How to run

1. **Environment**
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Workspace.** Make a new folder and put the input files in it (table below; they are deposited on Figshare, folder `inputs/`). All outputs are written into this folder, next to the inputs.
3. **Run the notebooks in order**, each top to bottom in **one kernel**.
   In the first code cell set `WORKSPACE` to your folder. The second code cell is the **preflight**: it lists every file the notebook needs and stops if any is missing.
4. **Check the result.** The notebooks end with reconciliation gates that compare row counts and totals with the released database.
   `python tools/compare_releases.py <reference_release_dir> <your_release_dir>` compares two releases column by column.

Rules every notebook follows: a cell never overwrites an existing output (it stops instead); nothing is dropped, only flagged; the end products are Parquet.
Notebook 1 is one long process (hours; the GeoNames dump is large), and its cells share variables, so run it in a single session.
Downloads inside the notebooks (GeoNames, World Bank, Eurostat, Nomis/ONS) are cached in `geo_work/` in the workspace. These sources are revised over time, so a rerun with fresh downloads can differ slightly from the released files.

### Input files

All inputs are provided with the release on Figshare. File names are as the notebooks expect them inside the workspace.

**Raw public data**

| File | Source | Notebook |
|---|---|---|
| `Erasmus-KA1-Mobility-Data-*.xlsx` (one per year 2014–2022) | Erasmus+ KA1 mobility data, European Commission / EU Open Data Portal | 1 |
| `Erasmus-KA2-Mobility-Data.xlsx` | Erasmus+ KA2 mobility data (sheet `full`), same portal | 1 |
| `eter-export-selected-1761480185883.xlsx` | ETER custom export (sheet `full`, 35 columns, REFYEAR 2011–2022). A later export is a newer ETER release and is not identical | 1, 2, 3 |
| `NUTS_RG_01M_2021_3035*` | Eurostat GISCO NUTS 2021 regions, 1:1M, EPSG:3035 | 1, 3 |
| `eurostat_population_nuts3_raw.csv`, `eurostat_gdp_nuts3_raw.csv`, `eurostat_gdp_nuts2_raw.csv`, `eurostat_gdp_country_raw.csv`, `eurostat_crime_nuts2_raw.csv` | Eurostat downloads; the dataset codes are in each file header | 1 |
| `API_NY.GDP.MKTP.CD_DS2_en_excel_v2_130130.xls` | World Bank, GDP (current US$) | 1 |
| `6-dimensions-for-website-2015-08-16.xls` | Hofstede Insights, 6 cultural dimensions (2015) | 2 |
| `student_merged.csv`, `5-teacher_merged.csv` | Erasmus LLP 2008–2013 student and teaching-staff mobility, yearly files merged (`;`-delimited, UTF-8) | 3 |

**Files from the previous release** (read by notebook 1): `erasmus_MASTER.csv`, `erasmus_NODES.csv`, `erasmus_COUNTRY_PANEL.csv`, `erasmus_COUNTRY_PANEL_v2.csv`, `erasmus_eter_linkage.csv`.
`eter_ror_validation_COMPLETE.csv`, `erasmus_with_nuts3_and_eter_FINAL.csv` and `ror_data_complete.csv` are optional: notebook 1 only profiles them and does not use them as data.

**Decisions and archived files**

| File | What it is | Notebook |
|---|---|---|
| `geo_work/signoff_workbook_v2.xlsx` | The decided ETER sign-off workbook (non-HEI links, ETER proposals, prefix flags, homonyms, successor map). Notebook 2 applies it | 2 |
| `node_edge_db_v3/parquet/nodes_v3_10.parquet`, `node_edge_db_v3/README_v3_10.txt`, `node_edge_db_v3/data_dictionary_v3_10.csv`, `geo_work/external_v3_9/country_coord_changes_v3_10.csv` | The v3.10 node files, read by the consolidation step of notebook 2 | 2 |
| `node_edge_db_FINAL_v2_parquet_only/parquet/nodes_final_v2.parquet`, `edges_full_final_v2.parquet`, `edges_student_final_v2.parquet` | The release v2 data files, read by the gates, the documentation and the deliverable steps of notebook 3 | 3 |

**Optional caches** (downloaded by the notebooks if absent): `geo_work/geonames/allCountries.zip`, `geo_work/external_v3_9/cities500.zip`, `geo_work/external_v3_2/*`, `geo_work/external_v3_4/*`, `geo_work/**/wb_*.json`.
Providing them with the inputs makes a rerun independent of the live download sites. `geo_work/c3a_test_results.pkl` is the optional comparison sample mentioned below.

Notebooks 2 and 3 also read the outputs of the notebook before them; their preflight cells list these.

An optional test sample from an ArcGIS geocoder (`c3a_test_results.pkl`) is used only for a comparison printout in notebook 1; if the file is absent, that printout is skipped and no data are affected.

## How to cite

Dataset and software (BibTeX):

```bibtex
@dataset{kiss_kosztyan_erasmus_2008_2023,
  author    = {Kiss, Dénes and Kosztyán, Zsolt Tibor},
  title     = {Erasmus+ Mobility 2008–2023: Institution-Level Node and Edge Database},
  year      = {2026},
  publisher = {Figshare},
  doi       = {10.6084/m9.figshare.35305951},
  note      = {Code: https://github.com/yrv5wg/Erasmus-mobility-2008-2023}
}
```

## Licence

Code: MIT. Data: CC BY 4.0, subject to the licences of the sources above (ETER, Eurostat, GeoNames CC BY 4.0, World Bank, Hofstede).
