"""Static name-closure analysis for notebook cells (no execution, no data needed).

For an ordered list of cells it reports, per cell, the module-level names the cell USES that
no earlier cell in the list (and no import / builtin) DEFINES.  An empty report means the
list is a self-contained replay: every function/variable a cell relies on is created by a
cell that runs before it.
"""
from __future__ import annotations
import ast, builtins, symtable, json, sys
from pathlib import Path

BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "display", "get_ipython"}


def load_cells(nb_path):
    nb = json.loads(Path(nb_path).read_text(encoding="utf-8"))
    out = {}
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            out[i] = "".join(c["source"])
    return out


def _walk_scope(tbl, module_level, defined, used):
    for s in tbl.get_symbols():
        n = s.get_name()
        if module_level:
            if s.is_assigned() or s.is_imported() or s.is_namespace():
                defined.add(n)
            if s.is_referenced():
                used.add(n)
        else:
            # inside a function / class / comprehension: names resolved from module scope
            if s.is_global() and s.is_referenced():
                used.add(n)
            if s.is_global() and s.is_assigned():      # 'global x; x = ...'
                defined.add(n)
    for ch in tbl.get_children():
        _walk_scope(ch, False, defined, used)


def cell_names(src):
    """(defined, used) module-level name sets for one cell source."""
    defined, used = set(), set()
    try:
        top = symtable.symtable(src, "<cell>", "exec")
    except SyntaxError as e:
        raise SyntaxError(f"cell does not compile: {e}") from e
    _walk_scope(top, True, defined, used)
    # names bound by 'for x in', 'with .. as', 'except .. as' are is_assigned() already.
    return defined, used


def check_sequence(seq, cells_by_nb):
    """seq: list of (nb_key, cell_idx).  Returns list of (nb_key, idx, sorted_undefined_names)."""
    avail = set(BUILTINS)
    report = []
    for key, idx in seq:
        src = cells_by_nb[key][idx]
        d, u = cell_names(src)
        # a name defined in the same cell counts as available (order inside a cell is the author's)
        missing = sorted(n for n in u if n not in avail and n not in d)
        report.append((key, idx, missing))
        avail |= d
    return report


def definers(name, cells_by_nb, upto=None):
    """All cells (nb_key, idx) that define `name` at module level (for finding what to add)."""
    res = []
    for key, cells in cells_by_nb.items():
        for idx, src in cells.items():
            try:
                d, _ = cell_names(src)
            except SyntaxError:
                continue
            if name in d:
                res.append((key, idx))
    return res


if __name__ == "__main__":
    print(__doc__)
