"""Workspace configuration.

The original notebooks hard-code the author's absolute paths.  The runner rewrites those literals
at execution time (the notebooks themselves are never modified), pointing them at ONE workspace folder.
Layout inside the workspace is identical to the author's ERASMUS-DATA-2023 folder (see docs/INPUTS.md).
"""
from __future__ import annotations
import os, unicodedata
from dataclasses import dataclass
from pathlib import Path

OLD_ER = "/Users/deneskiss/Desktop/Dénes/Egyetem/Phd/Dissertation/ERASMUS-DATA-2023"
OLD_ROOT = "/Users/deneskiss/Desktop/Dénes/Egyetem/Phd/Dissertation"

REPO = Path(__file__).resolve().parents[1]


@dataclass
class Config:
    workspace: Path
    offline: bool = False

    @property
    def state_dir(self) -> Path:
        return self.workspace / ".repro"

    @property
    def state_file(self) -> Path:
        return self.state_dir / "state.json"


def _variants(s: str):
    return {s, unicodedata.normalize("NFC", s), unicodedata.normalize("NFD", s)}


def substitute_paths(src: str, workspace: Path) -> str:
    """Replace the author's absolute path literals by the workspace path (longest literal first)."""
    ws = workspace.resolve().as_posix()
    for old, new in ((OLD_ER, ws), (OLD_ROOT, workspace.resolve().parent.as_posix())):
        for v in sorted(_variants(old), key=len, reverse=True):
            src = src.replace(v, new)
    return src


def load_config(workspace: str | None = None, offline: bool = False) -> Config:
    ws = workspace or os.environ.get("ERASMUS_WORKSPACE")
    if not ws:
        cfg = REPO / "config.yaml"
        if cfg.exists():
            import yaml
            ws = (yaml.safe_load(cfg.read_text()) or {}).get("workspace")
    if not ws:
        raise SystemExit("No workspace. Pass --workspace PATH, set ERASMUS_WORKSPACE, or copy config.example.yaml to config.yaml.")
    p = Path(ws).expanduser()
    if not p.is_absolute():
        p = (REPO / p).resolve()
    return Config(workspace=p, offline=offline)
