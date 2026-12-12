"""Reconciliation gates (read-only).  Expected numbers are the values signed off for the released files."""
from __future__ import annotations
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq

V1 = {"nodes_final": (44110, 80), "edges_full_final": (6934945, 23), "edges_student_final": 5537304, "edges_zero_participant_rows_final": (20, 26)}
V2 = {"nodes_final_v2": (45910, 83), "edges_full_final_v2": (8291723, 26), "edges_student_final_v2": 6699733, "legacy_edges": 1356778,
      "legacy_students": 1162429, "legacy_staff": 194349, "crosswalk": (3504, 32), "new_nodes": (1800, 80), "legacy_endpoints": 2713556,
      "duration_total": 681441118,
      "tiers_source": {"A": 1326221, "B": 29242, "C": 1212, "B_ambig": 103}, "tiers_target": {"A": 1328241, "B": 25472, "C": 2949, "B_ambig": 116}}


class Gate:
    def __init__(self, name):
        self.name, self.res = name, []

    def chk(self, label, cond, extra=""):
        self.res.append(bool(cond)); print(f"  [{'PASS' if cond else 'FAIL'}] {label} {extra}")

    def done(self):
        ok = all(self.res); print(f"\n  {self.name}: {'ALL PASS' if ok else 'REVIEW NEEDED'} ({sum(self.res)}/{len(self.res)})"); return ok


def verify_v1(ws: Path) -> bool:
    FP = ws / "node_edge_db_FINAL_parquet_only" / "parquet"; g = Gate("RELEASE v1 GATE")
    for k, v in V1.items():
        p = FP / f"{k}.parquet"
        if not p.exists():
            g.chk(f"{k} present", False); continue
        md = pq.ParquetFile(p).metadata
        if isinstance(v, tuple):
            g.chk(f"{k} shape {v}", (md.num_rows, md.num_columns) == v, f"(found {md.num_rows:,} x {md.num_columns})")
        else:
            g.chk(f"{k} rows {v:,}", md.num_rows == v, f"(found {md.num_rows:,})")
    return g.done()


def verify_v2(ws: Path) -> bool:
    FP = ws / "node_edge_db_FINAL_parquet_only" / "parquet"; LG = ws / "geo_work" / "legacy_v1"
    D = ws / "node_edge_db_FINAL_v2_parquet_only"; PD_ = D / "parquet"; g = Gate("RELEASE v2 FROM-DISK GATE")
    U = pq.read_table(PD_ / "edges_full_final_v2.parquet"); US = pq.read_table(PD_ / "edges_student_final_v2.parquet")
    N2 = pq.read_table(PD_ / "nodes_final_v2.parquet"); E0 = pq.read_table(FP / "edges_full_final.parquet")
    L = pq.read_table(LG / "edges_legacy_v1.parquet"); ES0 = pq.read_table(FP / "edges_student_final.parquet", columns=["Edge_ID"])
    N0 = pq.read_table(FP / "nodes_final.parquet"); NN = pq.read_table(LG / "nodes_new_eter_v2.parquet")
    n0 = E0.num_rows; names23 = E0.schema.names; keep = [c for c in names23 if c not in ("Source_conf", "Target_conf")]
    g.chk("edges rows = 6,934,945 + 1,356,778", U.num_rows == V2["edges_full_final_v2"][0], f"({U.num_rows:,} x {U.num_columns})")
    g.chk("edge columns = 26", U.num_columns == 26); g.chk("Edge_ID unique", pc.count_distinct(U["Edge_ID"]).as_py() == U.num_rows)
    g.chk("existing 2014+ rows identical to edges_full_final (all 23 columns)", U.slice(0, n0).select(names23).equals(E0))
    g.chk("legacy block identical to edges_legacy_v1 except Source_conf/Target_conf", U.slice(n0).select(keep).equals(L.select(keep)))
    g.chk("existing rows: Year_Basis calendar_year_of_start_month, pre-tier null", pc.all(pc.equal(U.slice(0, n0)["Year_Basis"], "calendar_year_of_start_month")).as_py() and U.slice(0, n0)["Source_conf_pre_legacy_tier"].null_count == n0)
    ub = U.slice(n0)
    g.chk("legacy rows: Year_Basis academic_year_start, pre-tier = v1 value (all A)", pc.all(pc.equal(ub["Year_Basis"], "academic_year_start")).as_py() and pc.all(pc.equal(ub["Source_conf_pre_legacy_tier"], "A")).as_py() and pc.all(pc.equal(ub["Target_conf_pre_legacy_tier"], "A")).as_py())
    ts = ub["Source_conf"].to_pandas().value_counts().to_dict(); tt = ub["Target_conf"].to_pandas().value_counts().to_dict()
    g.chk("legacy tiers only A / B / B_ambig / C", set(ts) | set(tt) <= {"A", "B", "B_ambig", "C"})
    g.chk("Source_conf tier counts equal the signed-off release", ts == V2["tiers_source"], f"({ts})"); g.chk("Target_conf tier counts equal the signed-off release", tt == V2["tiers_target"], f"({tt})")
    ids = pc.unique(N2["Node_ID"])
    g.chk("every Source/Target Node_ID exists in nodes_final_v2", bool(pc.all(pc.is_in(U["Source_Node_ID"], value_set=ids)).as_py()) and bool(pc.all(pc.is_in(U["Target_Node_ID"], value_set=ids)).as_py()))
    g.chk("nodes: 45,910 rows = 4,591 nodes x 10 years, (Node_ID, Year) unique", N2.num_rows == 45910 and pc.count_distinct(N2["Node_ID"]).as_py() == 4591 and N2.select(["Node_ID", "Year"]).group_by(["Node_ID", "Year"]).aggregate([]).num_rows == 45910)
    g.chk("existing node rows identical (80 original columns)", N2.slice(0, N0.num_rows).select(N0.schema.names).equals(N0))
    g.chk("new node rows identical to nodes_new_eter_v2", N2.slice(N0.num_rows).select(NN.schema.names).equals(NN.cast(N0.schema)))
    lp = N2.select(["legacy_endpoint_participants"]).to_pandas()
    g.chk("legacy endpoints in nodes = 2,713,556 (10 identical year-rows per node)", int(lp.legacy_endpoint_participants.sum()) == V2["legacy_endpoints"] * 10)
    ep = pd.concat([L["Source_Node_ID"].to_pandas(), L["Target_Node_ID"].to_pandas()]).value_counts()
    nd = N2.select(["Node_ID", "Year", "legacy_endpoint_participants"]).to_pandas(); nd = nd[nd.Year == 2023].set_index("Node_ID").legacy_endpoint_participants
    g.chk("per-node legacy endpoints equal edge counts for every node", (nd.reindex(ep.index).to_numpy() == ep.to_numpy()).all() and int(nd.sum()) == V2["legacy_endpoints"])
    dur = pc.sum(U["Duration_Days"]).as_py()
    g.chk("Duration_Days total reconciles", pc.sum(E0["Duration_Days"]).as_py() + pc.sum(L["Duration_Days"]).as_py() == dur == V2["duration_total"], f"({dur:,})")
    lst = pc.sum(pc.equal(L["Role"], "Student")).as_py()
    g.chk("student view = existing student file + legacy students", US.num_rows == ES0.num_rows + lst == V2["edges_student_final_v2"], f"({US.num_rows:,})")
    g.chk("student view contains only Role=Student", pc.all(pc.equal(US["Role"], "Student")).as_py())
    g.chk("existing student Edge_IDs all in student view", pc.all(pc.is_in(ES0["Edge_ID"], value_set=US["Edge_ID"].combine_chunks())).as_py())
    AS = pq.read_table(PD_ / "legacy_student_attributes_final_v2.parquet", columns=["Edge_ID"]); AT = pq.read_table(PD_ / "legacy_staff_attributes_final_v2.parquet", columns=["Edge_ID"])
    g.chk("attribute tables cover exactly the legacy Edge_IDs", AS.num_rows + AT.num_rows == L.num_rows and bool(pc.all(pc.is_in(pa.concat_arrays([AS["Edge_ID"].combine_chunks(), AT["Edge_ID"].combine_chunks()]), value_set=L["Edge_ID"].combine_chunks())).as_py()))
    nc = NN.to_pandas(); nc = nc[nc.Crime_Combined.isna()]; n3 = N0.to_pandas(); n3 = n3[n3.node_type == "NUTS3"].set_index(["Node_ID", "Year"]).Crime_Combined
    inh = [pd.isna(n3.get(("NUTS3_" + gc, y), np.nan)) for gc, y in zip(nc.Geo_Code, nc.Year)]
    g.chk("new-node empty Crime_Combined rows are inherited NUTS3 gaps", all(inh), f"({len(inh)} rows)")
    return g.done()
