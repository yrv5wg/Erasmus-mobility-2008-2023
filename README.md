# Erasmus+ Mobility 2008–2023: Institution-Level Node and Edge Database

![Code: MIT](https://img.shields.io/badge/code-MIT-blue) ![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-green) ![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

An institution-level network database of Erasmus mobility in Europe, 2008–2023, and the code that builds it.
Every mobility is an **edge** between two **nodes** (higher-education institutions, or a place when the institution is unknown). Every node carries geography
(NUTS3 region, coordinates), institutional attributes (ETER) and regional and country context (Eurostat, World Bank, Hofstede).

It extends the 2014–2023 Erasmus+ KA2 dataset ([Erasmus-mobility-2014-2023](https://github.com/yrv5wg/Erasmus-mobility-2014-2023),
Figshare DOI [10.6084/m9.figshare.31718764](https://doi.org/10.6084/m9.figshare.31718764)) to KA1 and KA2 mobilities 2014–2023 plus the Erasmus LLP mobilities 2008–2013.

## Authors (creators)

| | |
|---|---|
| **Dénes Kiss** (corresponding author) | Faculty of Business and Economics, University of Pannonia, Veszprém, Hungary · kiss.denes@gtk.uni-pannon.hu |
| **Zsolt Tibor Kosztyán** | Faculty of Business and Economics, University of Pannonia, Veszprém, Hungary · kosztyan.zsolt@gtk.uni-pannon.hu |

A Data Descriptor for this dataset is in preparation. Citation: see [`CITATION.cff`](CITATION.cff) and the section *How to cite* below.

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

```
Code Base/     all code to rebuild the database from the raw inputs (see Code Base/README.md)
Source Files/  supporting source files
CITATION.cff   citation metadata
license        MIT licence for the code
```

The input files (raw downloads, the earlier release, the legacy files) and the released database are deposited on Figshare. The deposit DOI is added here when it is minted.

## Rebuilding the database

The build runs in three notebooks, in this order. Each starts with a **preflight cell** that checks every file it needs before anything runs.

| Notebook | Builds |
|---|---|
| `01_build_v1_database.ipynb` | raw KA1/KA2 → place keys → GeoNames → endpoint resolution → ETER matching → nodes and edges v1 |
| `02_build_v3_and_release_v1.ipynb` | World Bank and Hofstede supplements, ETER sign-off, node fills v3.1–v3.9, consolidated release v1 |
| `03_legacy_2008_2013_and_release_v2.ipynb` | legacy crosswalk, legacy edges, 180 new ETER nodes, release v2, four-file deliverable |

Instructions, input list and checks: [`Code Base/README.md`](Code%20Base/README.md).

## How to cite

Dataset and software (BibTeX; the Figshare DOI is added after deposit):

```bibtex
@dataset{kiss_kosztyan_erasmus_2008_2023,
  author    = {Kiss, Dénes and Kosztyán, Zsolt Tibor},
  title     = {Erasmus+ Mobility 2008--2023: Institution-Level Node and Edge Database},
  year      = {2026},
  publisher = {Figshare},
  note      = {Code: https://github.com/yrv5wg/Erasmus-mobility-2008-2023}
}
```

The earlier 2014–2023 KA2 dataset: Figshare, https://doi.org/10.6084/m9.figshare.31718764.

## Licence

Code: MIT (`license`). Data: CC BY 4.0, subject to the licences of the sources above (ETER, Eurostat, GeoNames CC BY 4.0, World Bank, Hofstede).
