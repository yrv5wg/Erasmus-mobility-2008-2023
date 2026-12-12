"""Load notebook cells and execute them verbatim (path-substituted) in a shared namespace."""
from __future__ import annotations
import ast, contextlib, io, json, sys, time, traceback
from pathlib import Path
from .config import REPO, substitute_paths

NOTEBOOKS = {
    "A": REPO / "provenance" / "01_node_edge_DB.ipynb",
    "B": REPO / "provenance" / "02_node_edge_new_data.ipynb",
    "C": REPO / "provenance" / "03_legacy_merged.ipynb",
}
_cache: dict[str, dict[int, str]] = {}


def notebook_cells(key: str) -> dict[int, str]:
    if key not in _cache:
        nb = json.loads(NOTEBOOKS[key].read_text(encoding="utf-8"))
        _cache[key] = {i: "".join(c["source"]) for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"}
    return _cache[key]


def parse_ref(ref: str) -> tuple[str, int]:
    k, i = str(ref).split(":")
    return k, int(i)


def cell_source(ref: str) -> str:
    k, i = parse_ref(ref)
    return notebook_cells(k)[i]


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
        return len(s)

    def flush(self):
        for st in self.streams:
            st.flush()


def prepare(ref: str, workspace: Path, patches: list[dict] | None) -> str:
    src = substitute_paths(cell_source(ref), workspace)
    for p in patches or []:
        if p["cell"] != ref:
            continue
        if p["old"] not in src:
            raise RuntimeError(f"patch for {ref} does not match (notebook changed?): {p['old'][:80]!r}")
        src = src.replace(p["old"], p["new"])
    return src


def run_cell(ref: str, src: str, ns: dict, tolerate: list[str] | None = None, log=print):
    """Execute one cell.  tolerate: statements whose exception text contains one of these substrings are
    skipped (used ONLY for evaluation-only reads of the ArcGIS test sample; data-producing statements never match)."""
    label = f"<{ref}>"
    tree = ast.parse(src, label)
    if not tolerate:
        exec(compile(tree, label, "exec"), ns)
        return
    for stmt in tree.body:
        mod = ast.Module([stmt], [])
        try:
            exec(compile(mod, label, "exec"), ns)
        except Exception as e:  # noqa: BLE001
            if any(t in f"{type(e).__name__}: {e}" for t in tolerate):
                log(f"  [tolerated] {ref} line {stmt.lineno}: {type(e).__name__}: {str(e)[:140]} (evaluation-only input not present)")
            else:
                raise


def fresh_namespace() -> dict:
    ns = {"__name__": "__main__", "__builtins__": __builtins__}
    ns["display"] = lambda *a, **k: print(*a)
    return ns
