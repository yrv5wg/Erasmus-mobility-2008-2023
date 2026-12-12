import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erasmus_repro import cells as cl, closure as C
from erasmus_repro.stages import load_stages
from erasmus_repro.config import OLD_ER, OLD_ROOT

WS = Path("/tmp/ws_static")


def test_every_stage_is_closed_compiles_and_patches_apply():
    nbs = {k: cl.notebook_cells(k) for k in "ABC"}
    ids = [s.id for s in load_stages()]; assert len(ids) == len(set(ids))
    for s in load_stages():
        if s.kind != "cells":
            continue
        assert not [m for _, _, m in C.check_sequence([cl.parse_ref(r) for r in s.cells], nbs) if m], s.id
        applied = set()
        for r in s.cells:
            src = cl.prepare(r, WS, s.patches); compile(src, r, "exec")
            assert "/Users/deneskiss" not in src, f"{r}: absolute author path left after substitution"
            applied |= {p["cell"] for p in s.patches if p["cell"] == r}
        assert applied == {p["cell"] for p in s.patches}, f"{s.id}: patch targets a cell that is not in the stage"
        for ref in s.tolerate:
            assert ref in s.cells


def test_no_cell_is_listed_twice_across_stages():
    seen = {}
    for s in load_stages():
        for r in s.cells:
            assert r not in seen, f"{r} in {seen[r]} and {s.id}"; seen[r] = s.id
