"""Write pipeline/inputs.lock.json: sha256 of every input file found in the workspace (run once on the machine that holds the
original inputs, commit the lock).  Others then run `python run.py inputs` to confirm they hold byte-identical inputs."""
import argparse, glob, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
from erasmus_repro.config import REPO
from erasmus_repro.inputs import sha256

ap = argparse.ArgumentParser(); ap.add_argument("--workspace", required=True); a = ap.parse_args()
ws = Path(a.workspace); lock = {}
for it in yaml.safe_load((REPO / "pipeline" / "inputs.yaml").read_text(encoding="utf-8"))["inputs"]:
    hits = [Path(p) for p in glob.glob(str(ws / it["path"]), recursive=True)]
    files = [h for h in hits if h.is_file()] + [f for h in hits if h.is_dir() for f in h.rglob("*") if f.is_file()]
    if files:
        lock[it["id"]] = {f.name: sha256(f) for f in files}
        print(f"{it['id']:24s} {len(files)} file(s)")
(REPO / "pipeline" / "inputs.lock.json").write_text(json.dumps(lock, indent=1, sort_keys=True))
print("wrote pipeline/inputs.lock.json")
