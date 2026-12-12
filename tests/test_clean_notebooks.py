import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_clean_notebooks as B
from erasmus_repro import closure as C

NBS = sorted((Path(__file__).resolve().parents[1] / "notebooks").glob("*.ipynb"))


def test_every_notebook_cell_is_an_original_cell_plus_documented_edits():
    assert len(NBS) == 3
    for f in NBS:
        for c in json.loads(f.read_text(encoding="utf-8"))["cells"]:
            ref = c["metadata"].get("source_ref")
            if ref:
                assert "".join(c["source"]) == B.transform(ref), f"{f.name} {ref} deviates from the original cell"


def test_each_notebook_is_self_contained_in_one_kernel_and_has_no_author_path():
    for f in NBS:
        avail, text = set(C.BUILTINS), f.read_text(encoding="utf-8")
        assert "/Users/deneskiss" not in text
        for c in json.loads(text)["cells"]:
            if c["cell_type"] != "code":
                continue
            src = "".join(c["source"]); compile(src, f.name, "exec"); d, u = C.cell_names(src)
            assert not [n for n in u if n not in avail and n not in d], (f.name, src[:80])
            avail |= d


def test_all_cells_of_the_original_stages_are_covered():
    from erasmus_repro.stages import load_stages
    want = {r for s in load_stages() for r in s.cells}
    have = {c["metadata"]["source_ref"] for f in NBS for c in json.loads(f.read_text(encoding="utf-8"))["cells"] if c["metadata"].get("source_ref")}
    assert want == have, (sorted(want - have), sorted(have - want))


def _preflight_cell(f):
    cs = json.loads(f.read_text(encoding="utf-8"))["cells"]
    i = next(n for n, c in enumerate(cs) if c["cell_type"] == "markdown" and "".join(c["source"]).startswith("## 0. Preflight"))
    return "".join(cs[i + 1]["source"])


def test_preflight_is_first_and_checks_everything_before_any_work(tmp_path):
    import io, contextlib
    for f in NBS:
        cs = json.loads(f.read_text(encoding="utf-8"))["cells"]
        codes = [c for c in cs if c["cell_type"] == "code"]
        assert "PREFLIGHT" in "".join(codes[1]["source"])          # second code cell, right after setup
        src = _preflight_cell(f)
        ns = {"WORKSPACE": tmp_path / f.stem}
        (tmp_path / f.stem).mkdir()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(src, ns)
            raise RuntimeError("empty workspace passed preflight")
        except AssertionError as e:
            assert "required file(s) missing" in str(e)
        for pat, _ in ns["REQUIRED"]:                              # create every required file -> must pass
            p = tmp_path / f.stem / pat.replace("**/", "").replace("*", "x")
            p.parent.mkdir(parents=True, exist_ok=True); p.touch()
        with contextlib.redirect_stdout(io.StringIO()):
            exec(src, ns)
