"""Derive the three user-facing notebooks (notebooks/) from the author's working notebooks (provenance/).

Nothing is re-written by hand: every code cell is an original cell, changed only by `transform()`:
  1. the author's absolute path literal -> WORKSPACE_STR (one setup cell per notebook),
  2. four guards that skip the evaluation-only ArcGIS comparison when its optional test sample is absent,
  3. two run-mode fixes (WRITE = True in B:46; fixed output folder name in B:61).
Cells that are read-only diagnostics or superseded versions are left out (they stay in provenance/).
tests/test_clean_notebooks.py re-derives every cell and fails if a notebook cell deviates from this script.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erasmus_repro.config import OLD_ER, OLD_ROOT, REPO
from erasmus_repro import cells as cl

ARC = "(OUT / 'c3a_test_results.pkl')"
SKIP = 'print("ArcGIS evaluation sample (c3a_test_results.pkl) not available -> evaluation-only block skipped; no data is affected")'
EDITS = {
    "A:32": [("    a = pd.read_pickle(OUT / 'c3a_test_results.pkl')\n", f"    if not {ARC}.exists():\n        {SKIP}; return None\n    a = pd.read_pickle(OUT / 'c3a_test_results.pkl')\n")],
    "A:33": [("def arc_check(r1, r2):\n", f"def arc_check(r1, r2):\n    if not {ARC}.exists():\n        {SKIP}; return\n")],
    "A:35": [("def arc_check3(pairs):\n", f"def arc_check3(pairs):\n    if not {ARC}.exists():\n        {SKIP}; return\n")],
    "A:36": [("    a = pd.read_pickle(OUT / 'c3a_test_results.pkl')[['gkey', 'status', 'lat', 'lon']]",
              "    a = (pd.read_pickle(OUT / 'c3a_test_results.pkl') if (OUT / 'c3a_test_results.pkl').exists() else pd.DataFrame({c: pd.Series(dtype=object) for c in ['gkey', 'status', 'lat', 'lon']}))[['gkey', 'status', 'lat', 'lon']]")],
    "B:46": [("WRITE = False; TAG = 'v5'", "WRITE = True; TAG = 'v5'")],
    "B:61": [("FIN = next(p for p in (ROOT / 'node_edge_db_FINAL', ROOT / 'node_edge_db_FINAL_parquet_only', ROOT / 'node_edge_db_FINAL_parquet_only_2') if not p.exists())", "FIN = ROOT / 'node_edge_db_FINAL_parquet_only'")],
}


def transform(ref: str) -> str:
    s = cl.cell_source(ref)
    for old, new in EDITS.get(ref, []):
        assert s.count(old) >= 1, f"{ref}: edit anchor not found"
        s = s.replace(old, new)
    for v in {OLD_ER, OLD_ROOT}:
        pass
    s = re.sub(r"""(['"])""" + re.escape(OLD_ER) + r"""\1""", "WORKSPACE_STR", s)
    s = re.sub(r"""(['"])""" + re.escape(OLD_ROOT) + r"""\1""", "str(Path(WORKSPACE_STR).parent)", s)
    assert OLD_ROOT not in s and "/Users/" not in s, f"{ref}: author path remains"
    return s


def title(ref):
    for ln in cl.cell_source(ref).splitlines():
        t = ln.strip().lstrip("#= ").strip()
        if t and not set(t) <= set("#= "):
            return t[:170]
    return ""


import yaml
_SPEC = yaml.safe_load((REPO / "pipeline" / "inputs.yaml").read_text(encoding="utf-8"))["inputs"]
_ST = {st["id"]: st for st in yaml.safe_load((REPO / "pipeline" / "stages.yaml").read_text(encoding="utf-8"))["stages"]}
STAGES_OF = {
 "A": ["A_v1_database"],
 "B": ["B01_parquet_v1", "B02_world_bank", "B03_hofstede", "B04_nodes_v2", "B05_signoff_prep", "B06_candidate_nodes", "B07_apply_signoff", "B08_build_v3"] + [f"B09_v3_{i}" for i in range(1, 10)] + ["B10_v3_10", "B11_final_release_v1"],
 "C": ["C01_crosswalk", "C02_legacy_edges", "C03_new_eter_nodes", "C04_release_v2_data", "C05_gate_v2", "C06_docs_v2", "C07_deliverables"],
}
# files an earlier notebook creates, which this notebook then reads
UPSTREAM = {"A": [], "B": ("A_v1_database",), "C": ("B11_final_release_v1", "C04_release_v2_data")}


def preflight_lists(k):
    stages = STAGES_OF[k]
    produced_here = set()
    for sid in stages:
        if sid != "C04_release_v2_data":
            produced_here |= set(_ST[sid].get("produces") or [])
    req, opt = {}, {}
    for it in _SPEC:
        if set(it["needed_by"]) & set(stages):
            (req if it["required"] else opt)[it["path"]] = it["id"]
    for sid in stages:
        for r in (_ST[sid].get("requires") or []):
            if r not in produced_here: req.setdefault(r, "read by " + sid)
    for sid in UPSTREAM[k]:
        for r in (_ST[sid].get("produces") or []):
            if "*" not in r: req.setdefault(r, {"A_v1_database": "created by notebook 1", "B11_final_release_v1": "created by notebook 2", "C04_release_v2_data": "release v2 data file (existing, signed-off folder)"}[sid])
    if k == "B":   # v3.10 files and the sign-off are inputs of this notebook
        for r in _ST["B10_v3_10"]["produces"]: req.setdefault(r, "v3.10 file, read by B11")
    if k == "C":
        for r in _ST["C04_release_v2_data"]["produces"]: req.setdefault(r, "release v2 data file, read by C05/C06/C07")
    return req, opt


PREFLIGHT = '''# PREFLIGHT - every file this notebook reads and does not create itself.
# All are checked now, before any computation. The cell stops if any required file is absent.
import glob
REQUIRED = %s
OPTIONAL = %s
_missing = []
for _pat, _why in REQUIRED:
    _hits = glob.glob(str(WORKSPACE / _pat), recursive=True)
    print(f"  [{'OK     ' if _hits else 'MISSING'}] {_pat}   ({_why})")
    if not _hits: _missing.append(_pat)
for _pat, _why in OPTIONAL:
    _hits = glob.glob(str(WORKSPACE / _pat), recursive=True)
    print(f"  [{'ok     ' if _hits else 'absent '}] {_pat}   ({_why}; optional)")
assert not _missing, f"{len(_missing)} required file(s) missing in {WORKSPACE}:\\n  " + "\\n  ".join(_missing)
print(f"\\npreflight passed: {len(REQUIRED)} required files present")'''


def preflight(k):
    req, opt = preflight_lists(k)
    fmt = lambda d: "[\n" + "".join(f"    ({p!r}, {w!r}),\n" for p, w in d.items()) + "]"
    return PREFLIGHT % (fmt(req), fmt(opt))


def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t.splitlines(True)}
def code(src, ref=None):
    return {"cell_type": "code", "metadata": ({"source_ref": ref} if ref else {}), "source": src.splitlines(True), "outputs": [], "execution_count": None}


SETUP = '''# SETUP - the only line to edit
from pathlib import Path
WORKSPACE = Path("/path/to/NEW_EMPTY_FOLDER")     # a NEW folder that already holds the raw inputs (see README / pipeline/inputs.yaml)
WORKSPACE_STR = str(WORKSPACE.resolve())
assert WORKSPACE.is_dir(), f"{WORKSPACE} does not exist"
print("workspace:", WORKSPACE_STR)'''

NB = {
 "01_build_v1_database.ipynb": ("A", "# 1 - KA1 + KA2 raw files -> node_edge_db_v1\n\nRaw KA1/KA2 workbooks -> place-string keys -> GeoNames resolution -> endpoint resolution -> ETER matching -> node assignment -> edges and nodes (v1, CSV era).\n\n"
   "**Run top to bottom in ONE kernel** - the cells share live variables (GeoNames index, ETER lookup, ...). The first long cells need the GeoNames dump (downloaded once into `geo_work/geonames/`). "
   "Nothing is overwritten: every output is a new file and a cell refuses to run if its output exists.\n\nInputs: see `pipeline/inputs.yaml` (stage `A_v1_database`).", [
   ("1. Raw KA1/KA2 load and cache", [13, 14]),
   ("2. Place strings -> location keys (versions 1-5)", [18, 19, 23, 24, 25]),
   ("3. GeoNames: index, matching, ranking, token-split", [29, 30, 31, 32, 33, 34, 35, 36, 37]),
   ("4. Geo-resolution table (v1 -> v3)", [38, 39, 40, 41, 42, 43, 44]),
   ("5. Row-level raw tables and endpoint table", [45, 46, 47, 48]),
   ("6. Organisation-name place recovery", [49, 51, 52, 53]),
   ("7. Sibling / homonym audit, ETER validation, NUTS3 lookup", [54, 55, 56, 57, 58]),
   ("8. Endpoint resolution v2 and row-level join", [59, 61, 62, 63]),
   ("9. Node assignment (ETER cascade, approved overrides)", [67, 70, 71, 72, 73, 74, 75, 77]),
   ("10. Edges v1", [78]),
   ("11. Nodes v1 and documentation", [82, 86, 87]),
 ]),
 "02_build_v3_and_release_v1.ipynb": ("B", "# 2 - node_edge_db_v1 -> v3 -> consolidated release (parquet only)\n\nCSV to parquet, country-level supplements (World Bank, Hofstede), nodes v2, ETER sign-off preparation and application, v3 build, fills v3.1-v3.9, consolidated release `node_edge_db_FINAL_parquet_only`.\n\n"
   "Human input: the decided sign-off workbook `geo_work/signoff_workbook_v2.xlsx`. The v3.10 files (`nodes_v3_10.parquet`, README, dictionary, coordinate changes) are inputs of section 8 and are checked in the preflight cell.\n\n"
   "Downloads (cached in `geo_work/`): World Bank API, Eurostat API, Nomis, ONS lookup, GeoNames cities500.", [
   ("1. node_edge_db_v1 as parquet", [0]),
   ("2. Country-level supplements: World Bank, Hofstede", [3, 6]),
   ("3. Nodes v2 and node_edge_db_v2", [7, 9]),
   ("4. ETER sign-off preparation (proposals, suggested decisions, successor map)", [11, 23, 24, 25, 26, 27, 34, 35]),
   ("5. Candidate new ETER nodes and application of the sign-off decisions", [41, 46]),
   ("6. Build v3", [47]),
   ("7. Fills v3.1 - v3.9", [50, 51, 52, 54, 55, 56, 57, 59, 60]),
   ("8. Consolidated release v1", [61, "GATE_V1"]),
 ]),
 "03_legacy_2008_2013_and_release_v2.ipynb": ("C", "# 3 - add the 2008-2013 (LLP) mobilities -> release v2\n\nErasmus-code crosswalk (v1 -> v3), legacy edges, 180 new ETER nodes, release v2 data files, dictionary / README / manifest, four-file deliverable.\n\n"
   "Inputs: `student_merged.csv`, `5-teacher_merged.csv`, the release v1 folder from notebook 2, ETER export, NUTS shapefile, and the release v2 data files (`nodes_final_v2`, `edges_full_final_v2`, `edges_student_final_v2`). All are checked in the preflight cell before anything runs.", [
   ("1. Legacy code crosswalk (v1 -> v2 -> v3)", [7, 8, 9]),
   ("2. Legacy edges and attribute tables", [10]),
   ("3. New ETER nodes (180 x 10 years)", [15]),
   ("4. Release v2 gates", [16, "GATE_V2"]),
   ("5. Dictionary, README, manifest", [18]),
   ("6. Four-file deliverable folder", [19]),
 ]),
}



def embedded(module: str) -> str:
    return (REPO / "erasmus_repro" / f"{module}.py").read_text(encoding="utf-8")


def build():
    for fname, (k, intro, sections) in NB.items():
        cells = [md(intro), code(SETUP), md("## 0. Preflight"), code(preflight(k))]
        for head, items in sections:
            real = [i for i in items if isinstance(i, int)]
            lines = "".join(f"- `{k}:{i}` {title(f'{k}:{i}')}\n" for i in real)
            cells.append(md(f"## {head}\n\n" + (lines or "")))
            for it in items:
                if it == "GATE_V1":
                    cells.append(code("# reconciliation gate, release v1\n" + embedded("gates")))
                    cells.append(code("verify_v1(Path(WORKSPACE_STR))"))
                elif it == "GATE_V2":
                    cells.append(code("# reconciliation gate, release v2\n" + embedded("gates")))
                    cells.append(code("verify_v2(Path(WORKSPACE_STR))"))
                else: cells.append(code(transform(f"{k}:{it}"), f"{k}:{it}"))
        nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
        (REPO / "notebooks").mkdir(exist_ok=True)
        (REPO / "notebooks" / fname).write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
        print(fname, len(cells), "cells")


if __name__ == "__main__":
    build()
