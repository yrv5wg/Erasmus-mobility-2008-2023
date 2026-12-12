"""Synthetic miniature of the inputs of stage C04 (NOT real data) used to test erasmus_repro.release_v2 mechanically."""
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

E_COLS = ["Edge_ID", "Source_Node_ID", "Target_Node_ID", "Year", "Start_Month", "Duration_Days", "Role", "Activity_Type", "KA", "Source_Country", "Target_Country",
          "Source_conf", "Target_conf", "Source_basis", "Target_basis", "Source_Row", "flags", "Source_Node_ID_v2", "Target_Node_ID_v2", "Source_signoff_step",
          "Target_signoff_step", "Source_Group_ID", "Target_Group_ID"]


def make(ws: Path):
    FP = ws / "node_edge_db_FINAL_parquet_only" / "parquet"; FP.mkdir(parents=True); (FP.parent / "supporting").mkdir()
    LG = ws / "geo_work" / "legacy_v1"; LG.mkdir(parents=True)
    pq.write_table(pa.table({"x": [1]}), FP.parent / "supporting" / "geonames_capitals.parquet")
    nodes = ["NUTS3_AA1", "ETERX1", "COUNTRY_BB", "COUNTRY_UNKNOWN"]
    base = {c: None for c in E_COLS}
    rows = []
    for i in range(5):
        r = dict(base); r.update(Edge_ID=i + 1, Source_Node_ID=nodes[i % 4], Target_Node_ID=nodes[(i + 1) % 4], Year=2016, Duration_Days=30 + i, Role="Student" if i % 2 == 0 else "Staff",
                               Activity_Type="x", KA="KA1", Source_conf="A", Target_conf="B", Source_basis="eter_new", Target_basis="nuts3", Source_Row=f"KA1-2016:{i}", flags=None)
        rows.append(r)
    E0 = pd.DataFrame(rows)[E_COLS]
    E0["Edge_ID"] = E0.Edge_ID.astype("int64"); E0["Year"] = E0.Year.astype("int32"); E0["Duration_Days"] = E0.Duration_Days.astype("int32")
    pq.write_table(pa.Table.from_pandas(E0, preserve_index=False), FP / "edges_full_final.parquet")
    pq.write_table(pa.Table.from_pandas(E0[E0.Role == "Student"], preserve_index=False), FP / "edges_student_final.parquet")
    pq.write_table(pa.Table.from_pandas(E0.iloc[:0], preserve_index=False), FP / "edges_zero_participant_rows_final.parquet")
    N = pd.DataFrame({"Node_ID": np.repeat(nodes, 2), "Year": np.tile([2022, 2023], 4), "node_type": np.repeat(["NUTS3", "ETER", "COUNTRY", "COUNTRY"], 2), "Crime_Combined": np.nan, "Geo_Code": "AA1"})
    pq.write_table(pa.Table.from_pandas(N, preserve_index=False), FP / "nodes_final.parquet")
    NN = pd.DataFrame({"Node_ID": np.repeat(["ETERX2"], 2), "Year": [2022, 2023], "node_type": "ETER", "Crime_Combined": np.nan, "Geo_Code": "AA1"})
    pq.write_table(pa.Table.from_pandas(NN, preserve_index=False), LG / "nodes_new_eter_v2.parquet")
    # legacy
    S = pd.DataFrame({"from_hei": ["AA  UNI1", "AA UNI2", "BB UNI3"], "to_hei": ["BB UNI3", "AA UNI1", "ZZ UNI9"], "year": ["2008-2009"] * 3, "duration": ["2", "3", "1"]})
    T = pd.DataFrame({"from_hei": ["AA UNI2", "ZZ UNI9"], "to_hei": ["AA UNI1", "AA UNI1"], "year": ["2009-2010"] * 2, "lengthdays": ["5", "6"]})
    S.to_csv(ws / "student_merged.csv", sep=";", index=False); T.to_csv(ws / "5-teacher_merged.csv", sep=";", index=False)
    keys = ["AAUNI1", "AAUNI2", "BBUNI3", "ZZUNI9"]
    XW = pd.DataFrame({"key": keys, "method": ["eter_code", "located_nuts3", "located_country_fallback", "unknown_country_code"],
                       "code_flags": [None, "geo_conflict_gt50km", None, "unlocated_code"], "node_id": ["ETERX1", "NUTS3_AA1", "COUNTRY_BB", "COUNTRY_UNKNOWN"]})
    pq.write_table(pa.Table.from_pandas(XW, preserve_index=False), LG / "legacy_code_crosswalk_v3.parquet")
    nid = {k: n for k, n in zip(keys, XW.node_id)}
    fk = ["AAUNI1", "AAUNI2", "BBUNI3", "AAUNI2", "ZZUNI9"]; tk = ["BBUNI3", "AAUNI1", "ZZUNI9", "AAUNI1", "AAUNI1"]
    L = {c: [None] * 5 for c in E_COLS}
    L.update(Edge_ID=list(range(6, 11)), Source_Node_ID=[nid[k] for k in fk], Target_Node_ID=[nid[k] for k in tk], Year=[2008, 2008, 2008, 2009, 2009], Duration_Days=[60, 90, 30, 5, 6],
             Role=["Student"] * 3 + ["Staff"] * 2, Activity_Type="legacy", KA="LLP", Source_conf="A", Target_conf="A", Source_basis="eter_code", Target_basis="eter_code",
             Source_Row=["LLP-STUDENT:0", "LLP-STUDENT:1", "LLP-STUDENT:2", "LLP-TEACHER:0", "LLP-TEACHER:1"])
    Ld = pd.DataFrame(L)[E_COLS]; Ld["Edge_ID"] = Ld.Edge_ID.astype("int64"); Ld["Year"] = Ld.Year.astype("int32"); Ld["Duration_Days"] = Ld.Duration_Days.astype("int32")
    pq.write_table(pa.Table.from_pandas(Ld, preserve_index=False), LG / "edges_legacy_v1.parquet")
    pq.write_table(pa.table({"Edge_ID": pa.array([6, 7, 8], pa.int64())}), LG / "legacy_student_attributes_v1.parquet")
    pq.write_table(pa.table({"Edge_ID": pa.array([9, 10], pa.int64())}), LG / "legacy_staff_attributes_v1.parquet")
    return fk, tk
