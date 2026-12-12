from __future__ import annotations
import glob, hashlib, json
from pathlib import Path
import yaml
from .config import Config, REPO


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def check_inputs(cfg: Config, stage: str | None = None) -> bool:
    spec = yaml.safe_load((REPO / "pipeline" / "inputs.yaml").read_text(encoding="utf-8"))["inputs"]
    lock = {}
    lf = REPO / "pipeline" / "inputs.lock.json"
    if lf.exists():
        lock = json.loads(lf.read_text())
    ok = True
    for it in spec:
        if stage and stage not in it["needed_by"]:
            continue
        hits = sorted(Path(p) for p in glob.glob(str(cfg.workspace / it["path"]), recursive=True))
        tag = "OK     " if hits else ("MISSING" if it["required"] else "absent ")
        extra = ""
        if hits and it["id"] in lock:
            bad = [h.name for h in hits if h.is_file() and lock[it["id"]].get(h.name) not in (None, sha256(h))]
            if bad:
                tag, extra, ok = "CHANGED", f"  sha256 differs from lock: {bad[:3]}", False
        if not hits and it["required"]:
            ok = False
        print(f"  [{tag}] {it['id']:22s} {it['path']:55s} ({it['kind']}){extra}")
    return ok
