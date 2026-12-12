import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import pyarrow.compute as pc, pyarrow.parquet as pq
from make_toy_legacy import make
from erasmus_repro import release_v2


def test_tier_rule():
    t = release_v2.tier
    assert t("eter_code", None) == "A" and t("located_nuts3", None) == "A"
    assert t("located_nuts3", "geo_conflict_gt50km") == "B" and t("located_country_fallback", None) == "B"
    assert t("located_nuts3_ambiguous_eter", "no_nuts3_for_point") == "B_ambig" and t("eter_code", "ambiguous_eter_candidates") == "B_ambig"
    assert t("unlocated_country_fallback", "ambiguous_eter_candidates") == "C" and t("unknown_country_code", None) == "C"


def test_build_toy():
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d); make(ws); release_v2.build(ws)
        P = ws / "node_edge_db_FINAL_v2_parquet_only" / "parquet"
        U = pq.read_table(P / "edges_full_final_v2.parquet"); N = pq.read_table(P / "nodes_final_v2.parquet"); S = pq.read_table(P / "edges_student_final_v2.parquet")
        assert U.num_rows == 10 and U.num_columns == 26 and S.num_rows == 3 + 3 and set(S["Role"].to_pylist()) == {"Student"}
        L = U.slice(5)
        assert L["Source_conf"].to_pylist() == ["A", "B", "B", "B", "C"]      # AAUNI1 A, AAUNI2 flagged B, BBUNI3 country fallback B, AAUNI2 B, ZZUNI9 C
        assert L["Target_conf"].to_pylist() == ["B", "A", "C", "A", "A"]
        assert L["Source_conf_pre_legacy_tier"].to_pylist() == ["A"] * 5 and U.slice(0, 5)["Source_conf_pre_legacy_tier"].null_count == 5
        assert N.num_rows == 10 and N.num_columns == 5 + 3
        tot = pc.sum(N["legacy_endpoint_participants"]).as_py(); assert tot == 10 * 2   # 5 edges x 2 endpoints, 2 year-rows per node -> 10 endpoints x 2
        assert N.slice(0, 8).select(["Node_ID", "Year"]).equals(pq.read_table(ws / "node_edge_db_FINAL_parquet_only" / "parquet" / "nodes_final.parquet").select(["Node_ID", "Year"]))
        try:
            release_v2.build(ws); assert False
        except FileExistsError:
            pass
