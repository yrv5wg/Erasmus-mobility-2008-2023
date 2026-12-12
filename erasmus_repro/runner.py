from __future__ import annotations
import contextlib, glob, importlib, json, platform, sys, time, traceback
from pathlib import Path
from .config import Config
from .stages import Stage, load_stages
from . import cells as cl
from . import netguard


def _state(cfg: Config) -> dict:
    return json.loads(cfg.state_file.read_text()) if cfg.state_file.exists() else {}


def _save(cfg: Config, st: dict):
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    cfg.state_file.write_text(json.dumps(st, indent=1))


def _matches(ws: Path, pat: str) -> list[Path]:
    return sorted(Path(p) for p in glob.glob(str(ws / pat), recursive=True))


def missing_requires(cfg: Config, s: Stage) -> list[str]:
    return [r for r in s.requires if not _matches(cfg.workspace, r)]


def existing_produces(cfg: Config, s: Stage) -> list[str]:
    return [p for p in s.produces if _matches(cfg.workspace, p)]


def select(stages: list[Stage], frm=None, to=None, only=None) -> list[Stage]:
    ids = [s.id for s in stages]
    for x in (frm, to, *(only or [])):
        if x and x not in ids:
            raise SystemExit(f"unknown stage {x!r}; see `python run.py list`")
    if only:
        return [s for s in stages if s.id in only]
    i = ids.index(frm) if frm else 0
    j = ids.index(to) if to else len(ids) - 1
    return stages[i:j + 1]


def status_table(cfg: Config) -> list[tuple]:
    st = _state(cfg)
    rows = []
    for s in load_stages():
        rec = st.get(s.id, {})
        rows.append((s.id, rec.get("status", "-"), s.kind, len(s.cells) or ("script" if s.script else 0), s.title[:90]))
    return rows


def run_stage(cfg: Config, s: Stage, dry: bool = False) -> str:
    st = _state(cfg)
    if st.get(s.id, {}).get("status") == "done":
        return "skipped (already done in this workspace)"
    if s.kind == "missing":
        have = [_matches(cfg.workspace, p) for p in s.produces]
        if all(have):
            return "skipped (archived output files present in workspace)"
        absent = [p for p, h in zip(s.produces, have) if not h]
        raise SystemExit(f"[{s.id}] archived files missing in workspace (their producing cell is not in the notebooks):\n  " + "\n  ".join(absent))
    miss = missing_requires(cfg, s)
    if miss:
        raise SystemExit(f"[{s.id}] required inputs missing in workspace {cfg.workspace}:\n  " + "\n  ".join(miss) + "\n(see docs/INPUTS.md; `python run.py inputs`)")
    part = existing_produces(cfg, s)
    if part:
        raise SystemExit(f"[{s.id}] output already exists but the stage is not marked done (partial earlier run?):\n  " + "\n  ".join(part) +
                         "\nNothing is deleted or overwritten by this tool. Move those files aside (or use a fresh workspace) and rerun.")
    if dry:
        return "dry-run: inputs present, no outputs in the way"
    log_dir = cfg.state_dir / "logs"; log_dir.mkdir(parents=True, exist_ok=True)
    logf = open(log_dir / f"{s.id}.log", "w", encoding="utf-8")
    t0 = time.time(); st[s.id] = {"status": "running", "started": time.strftime("%Y-%m-%dT%H:%M:%S")}; _save(cfg, st)
    out = cl.Tee(sys.stdout, logf)
    try:
        with contextlib.redirect_stdout(out):
            print(f"=== {s.id}: {s.title}")
            netguard.install(cfg.state_dir / "network_log.jsonl", cfg.offline)
            if s.kind == "script":
                mod, fn = s.script.split(":")
                getattr(importlib.import_module(mod), fn)(cfg.workspace)
            else:
                ns = cl.fresh_namespace()
                for ref in s.cells:
                    if ref.startswith("FILE:"):
                        src = cl.substitute_paths(Path(ref[5:]).read_text(encoding="utf-8"), cfg.workspace)
                    else:
                        src = cl.prepare(ref, cfg.workspace, s.patches)
                    print(f"--- cell {ref}")
                    cl.run_cell(ref, src, ns, s.tolerate.get(ref), log=print)
            logf.flush()
        gone = [p for p in s.produces if not _matches(cfg.workspace, p)]
        if gone:
            raise RuntimeError("stage finished but expected outputs are missing: " + ", ".join(gone))
    except BaseException:
        st[s.id].update(status="failed", seconds=round(time.time() - t0, 1), error=traceback.format_exc()[-1500:]); _save(cfg, st)
        raise
    finally:
        logf.close()
    import pandas, pyarrow
    st[s.id].update(status="done", seconds=round(time.time() - t0, 1), finished=time.strftime("%Y-%m-%dT%H:%M:%S"),
                    python=platform.python_version(), pandas=pandas.__version__, pyarrow=pyarrow.__version__)
    _save(cfg, st)
    return f"done in {st[s.id]['seconds']} s"
