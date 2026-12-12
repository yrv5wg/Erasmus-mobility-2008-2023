"""Records (and optionally blocks) every network request issued by notebook cells.

--offline  : any request raises OfflineError naming the URL, i.e. tells you which snapshot file is missing.
online mode: URLs are appended to <workspace>/.repro/network_log.jsonl (provenance of downloaded inputs).
"""
from __future__ import annotations
import json, time, urllib.request
from pathlib import Path


class OfflineError(RuntimeError):
    pass


_installed = False
_cfg = {"offline": False, "log": None}


def install(log_path: Path, offline: bool):
    """Idempotent; the offline flag and log path may change between calls."""
    global _installed
    log_path.parent.mkdir(parents=True, exist_ok=True)
    _cfg.update(offline=offline, log=log_path)
    if _installed:
        return
    _installed = True

    def note(kind, url):
        if _cfg["offline"]:
            raise OfflineError(f"[offline mode] {kind} {url} requested. Put the cached snapshot file in the workspace "
                               f"(see docs/INPUTS.md, section 'snapshots') or rerun without --offline.")
        with open(_cfg["log"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "url": str(url)}) + "\n")

    try:
        import requests
        _orig = requests.sessions.Session.request

        def request(self, method, url, *a, **k):
            note(f"requests.{method}", url)
            return _orig(self, method, url, *a, **k)

        requests.sessions.Session.request = request
    except ImportError:
        pass

    _uo = urllib.request.urlopen

    def urlopen(url, *a, **k):
        note("urllib.urlopen", getattr(url, "full_url", url))
        return _uo(url, *a, **k)

    urllib.request.urlopen = urlopen
    _ur = urllib.request.urlretrieve

    def urlretrieve(url, *a, **k):
        note("urllib.urlretrieve", url)
        return _ur(url, *a, **k)

    urllib.request.urlretrieve = urlretrieve
