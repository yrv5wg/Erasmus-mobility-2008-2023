from __future__ import annotations
from dataclasses import dataclass, field
import yaml
from .config import REPO


@dataclass
class Stage:
    id: str
    title: str
    kind: str
    cells: list = field(default_factory=list)
    script: str | None = None
    namespace: str = "fresh"
    requires: list = field(default_factory=list)
    produces: list = field(default_factory=list)
    network: list = field(default_factory=list)
    patches: list = field(default_factory=list)
    tolerate: dict = field(default_factory=dict)
    notes: str = ""


def load_stages() -> list[Stage]:
    raw = yaml.safe_load((REPO / "pipeline" / "stages.yaml").read_text(encoding="utf-8"))
    return [Stage(**{k: v for k, v in s.items()}) for s in raw["stages"]]
