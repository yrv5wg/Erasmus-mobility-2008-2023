#!/usr/bin/env python
"""Command line entry point.   python run.py --help"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from erasmus_repro.config import load_config
from erasmus_repro.stages import load_stages
from erasmus_repro import runner


def main():
    ap = argparse.ArgumentParser(description="Replay stack for the Erasmus+ node/edge database")
    ap.add_argument("--workspace", help="fresh working folder holding the raw inputs (see docs/INPUTS.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="stages and their status in the workspace")
    p = sub.add_parser("inputs", help="check raw inputs against pipeline/inputs.yaml (and sha256 lock if present)"); p.add_argument("--stage")
    sub.add_parser("closure", help="static check that every stage's cell list is self-contained (no data needed)")
    sub.add_parser("compile", help="byte-compile every cell of every stage (no data needed)")
    r = sub.add_parser("run", help="run stages in order")
    r.add_argument("--from", dest="frm"); r.add_argument("--to"); r.add_argument("--only", nargs="*")
    r.add_argument("--offline", action="store_true", help="refuse any network request (use cached snapshots only)")
    r.add_argument("--dry-run", action="store_true", help="check inputs/outputs of each stage, execute nothing")
    sub.add_parser("verify", help="reconciliation gates on the workspace releases")
    a = ap.parse_args()

    if a.cmd in ("closure", "compile"):
        from erasmus_repro import closure as C, cells as cl
        nbs = {k: cl.notebook_cells(k) for k in "ABC"}; bad = 0
        for s in load_stages():
            if s.kind != "cells":
                continue
            seq = [cl.parse_ref(x) for x in s.cells]
            if a.cmd == "closure":
                miss = [(k, i, m) for k, i, m in C.check_sequence(seq, nbs) if m]
            else:
                miss = []
                for k, i in seq:
                    try: compile(cl.cell_source(f"{k}:{i}"), f"<{k}:{i}>", "exec")
                    except SyntaxError as e: miss.append((k, i, str(e)))
            print(f"{s.id:24s}", "OK" if not miss else miss); bad += bool(miss)
        sys.exit(1 if bad else 0)

    cfg = load_config(a.workspace, offline=getattr(a, "offline", False))
    if a.cmd == "list":
        print(f"workspace: {cfg.workspace}")
        for row in runner.status_table(cfg): print("  {:24s} {:8s} {:8s} {:>6} {}".format(*map(str, row)))
    elif a.cmd == "inputs":
        from erasmus_repro.inputs import check_inputs
        sys.exit(0 if check_inputs(cfg, a.stage) else 1)
    elif a.cmd == "run":
        for s in runner.select(load_stages(), a.frm, a.to, a.only):
            print(f"\n>>> {s.id}: {s.title}")
            print("    ->", runner.run_stage(cfg, s, dry=a.dry_run))
    elif a.cmd == "verify":
        from erasmus_repro import gates
        ok1 = gates.verify_v1(cfg.workspace); ok2 = gates.verify_v2(cfg.workspace); sys.exit(0 if ok1 and ok2 else 1)


if __name__ == "__main__":
    main()
