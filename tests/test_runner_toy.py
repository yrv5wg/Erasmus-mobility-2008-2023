import sys, json, tempfile
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erasmus_repro import cells as cl, runner, closure as C
from erasmus_repro.config import Config
from erasmus_repro.stages import Stage

TOY = Path(__file__).parent / "fixtures" / "toy.ipynb"


@pytest.fixture(autouse=True)
def toy(monkeypatch):
    monkeypatch.setitem(cl.NOTEBOOKS, "T", TOY); cl._cache.pop("T", None)


def mk(cells, **kw):
    return Stage(id="T1", title="toy", kind="cells", cells=[f"T:{i}" for i in cells], namespace="shared", **kw)


def test_substitution_state_tolerance_patch_no_overwrite(tmp_path):
    cfg = Config(workspace=tmp_path / "ws"); cfg.workspace.mkdir()
    s = mk([0, 1, 2, 3], produces=["geo_work/toy_out.parquet", "geo_work/toy_out2.parquet"], tolerate={"T:2": ["c3a_test_results.pkl"]},
           patches=[{"cell": "T:1", "old": "WRITE = False", "new": "WRITE = True"}])
    msg = runner.run_stage(cfg, s)
    assert msg.startswith("done") and (cfg.workspace / "geo_work" / "toy_out2.parquet").exists()
    assert runner.run_stage(cfg, s).startswith("skipped")                                   # rerun is a no-op
    cfg.state_file.unlink()
    with pytest.raises(SystemExit) as e:                                                    # partial outputs: refuse, never overwrite
        runner.run_stage(cfg, s)
    assert "never" in str(e.value).lower() or "nothing is deleted" in str(e.value).lower()


def test_tolerance_is_narrow(tmp_path):
    cfg = Config(workspace=tmp_path / "ws"); cfg.workspace.mkdir()
    s = mk([0, 1, 2, 3], tolerate={"T:2": ["some_other_file.pkl"]}, patches=[{"cell": "T:1", "old": "WRITE = False", "new": "WRITE = True"}])
    with pytest.raises(FileNotFoundError):
        runner.run_stage(cfg, s)
    assert json.loads(cfg.state_file.read_text())["T1"]["status"] == "failed"


def test_patch_mismatch_is_loud(tmp_path):
    cfg = Config(workspace=tmp_path / "ws"); cfg.workspace.mkdir()
    s = mk([0, 1], patches=[{"cell": "T:1", "old": "THIS DOES NOT EXIST", "new": "x"}])
    with pytest.raises(RuntimeError):
        runner.run_stage(cfg, s)


def test_offline_blocks_network(tmp_path):
    cfg = Config(workspace=tmp_path / "ws", offline=True); cfg.workspace.mkdir()
    s = Stage(id="T2", title="net", kind="cells", cells=["T:4"])
    with pytest.raises(Exception) as e:
        runner.run_stage(cfg, s)
    assert "offline" in str(e.value).lower()


def test_missing_input_message(tmp_path):
    cfg = Config(workspace=tmp_path / "ws"); cfg.workspace.mkdir()
    with pytest.raises(SystemExit) as e:
        runner.run_stage(cfg, mk([0], requires=["nope.csv"]))
    assert "nope.csv" in str(e.value)


def test_closure_detects_missing_state():
    nbs = {"T": cl.notebook_cells("T")}
    assert C.check_sequence([("T", 0), ("T", 1)], nbs)[1][2] == []
    assert "df" in C.check_sequence([("T", 1)], nbs)[0][2]          # cell 1 alone needs `df` from cell 0
