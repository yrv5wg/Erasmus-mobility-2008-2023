# Erasmus+ institution-level node/edge database - replay stack

Rebuilds the consolidated node/edge database (KA1 + KA2 2014-2023, Erasmus+ LLP 2008-2013 legacy mobilities, ETER / Eurostat / World Bank / Hofstede node attributes)
from raw inputs by replaying, **verbatim**, the cells of the three working notebooks that feed the release:

| notebook | content | stages |
|---|---|---|
| `notebooks/01_node_edge_DB.ipynb` | raw KA1/KA2 -> place keys -> GeoNames resolution -> endpoint resolution -> ETER matching -> node assignment -> `node_edge_db_v1` | `A_v1_database` |
| `notebooks/02_node_edge_new_data.ipynb` | v1 -> parquet, World Bank/Hofstede/Eurostat/Nomis fills, ETER sign-off, v3.1-v3.9, consolidated release `node_edge_db_FINAL_parquet_only` | `B01` ... `B11` |
| `notebooks/03_legacy_merged.ipynb` | 2008-2013 crosswalk, legacy edges, 180 new ETER nodes, release v2, four-file deliverable | `C01` ... `C07` |

Why a replay and not a rewrite: the released numbers were produced by exactly this code. The stack executes the same cells (path-substituted, never edited on disk),
chooses which cells matter (86 of 170 non-empty code cells; the rest are read-only diagnostics or superseded versions, `docs/CELL_INDEX.md`),
proves statically that each stage is self-contained (`python run.py closure`), and adds what a notebook lacks: input checks, no-overwrite state tracking, logs, reconciliation gates.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
pytest -q && python run.py closure && python run.py compile            # no data needed
python run.py --workspace /path/to/NEW_EMPTY_FOLDER inputs             # what is present / missing (docs/INPUTS.md)
python run.py --workspace /path/to/NEW_EMPTY_FOLDER run --dry-run
python run.py --workspace /path/to/NEW_EMPTY_FOLDER run                # everything;  --from B05_signoff_prep / --only C04_release_v2_data / --offline
python run.py --workspace /path/to/NEW_EMPTY_FOLDER verify             # reconciliation gates
python tools/compare_releases.py REFERENCE_RELEASE_DIR /path/to/NEW_EMPTY_FOLDER/node_edge_db_FINAL_v2_parquet_only
```
Stage A is one long process (hours). The GeoNames dump is large (download once; archive it).

## Read first
`docs/KNOWN_GAPS.md` - two cells missing from the notebooks (one reconstructed, one still to be supplied), inputs created outside the notebooks, and the fact that no full run has been done yet.
`docs/REPRODUCIBILITY.md` - what "reproducible" means at which level, and the acceptance procedure. `docs/STAGES.md` - every stage, its cells, inputs, outputs.

## Rules the stack keeps
Nothing dropped (flags only; old values in `*_v1`/`*_pre_*` columns). Nothing overwritten or deleted by the runner. Deliverables are parquet.
Contains data from GeoNames (https://www.geonames.org), licensed under CC BY 4.0. ArcGIS values are not used as data anywhere in this database.

## Layout
```
run.py  erasmus_repro/ (runner, cells, closure, gates, inputs, netguard, release_v2)  pipeline/ (stages.yaml, inputs.yaml)  notebooks/  docs/  tools/  tests/  missing_cells/
```
Licence: inherits from the forked repository (code and data licences to be confirmed before publication).
