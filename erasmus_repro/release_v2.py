"""RECONSTRUCTED writer of the release-v2 data files.

The notebook cell that originally wrote node_edge_db_FINAL_v2_parquet_only/parquet/* is not part of the
supplied notebook (its slot was overwritten by the verification cell "17b").  This module rebuilds the
same files from the specification recorded in (a) the verification gate (notebook 03, cell 17b -> erasmus_repro.gates.verify_v2),
(b) the provenance table inside notebook 03 cell 19 (ORIG) and (c) the release README.

It is validated, not trusted: `python run.py verify` must give ALL PASS, and
`python tools/compare_releases.py <your original release> <rebuilt release>` compares it table by table.

Specification
  edges_full_final_v2 = edges_full_final (23 columns, unchanged)  +  Year_Basis, Source_conf_pre_legacy_tier, Target_conf_pre_legacy_tier
                        followed by edges_legacy_v1 (Source_conf/Target_conf re-derived, v1 values moved to *_pre_legacy_tier).
  tier of a legacy endpoint (from the legacy code's crosswalk method / flags):
        C        method in {unlocated_country_fallback, unknown_country_code} or flag unlocated_code
        B_ambig  method in {located_nuts3_ambiguous_eter, eter_code_ambiguous_resolved} or flag ambiguous_eter_candidates
        B        method located_country_fallback or any flag of {geo_conflict_gt50km, low_location_confidence, few_location_estimates,
                 legacy_geocode_outside_code_country, border_reassigned_to_code_country, no_nuts3_for_point}
        A        otherwise
  edges_student_final_v2 = rows of edges_full_final_v2 with Role == 'Student'
  nodes_final_v2 = nodes_final + nodes_new_eter_v2 (cast to the nodes_final schema) + legacy_endpoint_participants_{student,staff,''}
                   (counts of legacy edge endpoints per node, identical on all 10 year-rows of a node; 0 where none)
"""
from __future__ import annotations
import hashlib, re, shutil
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq

key = lambda x: re.sub(r"\s+", "", str(x)).upper()
rd = lambda p: pd.read_csv(p, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[])
C_METHODS = {"unlocated_country_fallback", "unknown_country_code"}
AMBIG_METHODS = {"located_nuts3_ambiguous_eter", "eter_code_ambiguous_resolved"}
B_FLAGS = {"geo_conflict_gt50km", "low_location_confidence", "few_location_estimates", "legacy_geocode_outside_code_country",
           "border_reassigned_to_code_country", "no_nuts3_for_point"}


def tier(method, flags) -> str:
    f = {x for x in str(flags if flags is not None else "").split(";") if x and x not in ("None", "nan")}
    if method in C_METHODS or "unlocated_code" in f:
        return "C"
    if method in AMBIG_METHODS or "ambiguous_eter_candidates" in f:
        return "B_ambig"
    if method == "located_country_fallback" or (f & B_FLAGS):
        return "B"
    return "A"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def build(ws: Path):
    ER = Path(ws); FIN = ER / "node_edge_db_FINAL_parquet_only"; FP = FIN / "parquet"; LG = ER / "geo_work" / "legacy_v1"
    D = ER / "node_edge_db_FINAL_v2_parquet_only"; PD_ = D / "parquet"; SUP = D / "supporting"
    if D.exists():
        raise FileExistsError(f"{D} exists; never overwritten")
    PD_.mkdir(parents=True); SUP.mkdir()
    E0 = pq.read_table(FP / "edges_full_final.parquet"); L = pq.read_table(LG / "edges_legacy_v1.parquet")
    XW = pq.read_table(LG / "legacy_code_crosswalk_v3.parquet").to_pandas().set_index("key")
    S = rd(ER / "student_merged.csv"); T = rd(ER / "5-teacher_merged.csv")
    fk = pd.concat([S.from_hei.map(key), T.from_hei.map(key)], ignore_index=True); tk = pd.concat([S.to_hei.map(key), T.to_hei.map(key)], ignore_index=True)
    assert len(fk) == L.num_rows, "legacy CSVs and edges_legacy_v1 differ in length"
    exp = [f"LLP-STUDENT:{i}" for i in range(len(S))] + [f"LLP-TEACHER:{i}" for i in range(len(T))]
    assert L["Source_Row"].to_pylist() == exp, "edges_legacy_v1 row order does not match the legacy CSV order"
    code_tier = pd.Series([tier(m, f) for m, f in zip(XW["method"], XW["code_flags"])], index=XW.index)
    st_, tt_ = fk.map(code_tier), tk.map(code_tier)
    assert st_.notna().all() and tt_.notna().all(), "legacy code without crosswalk row"
    print("  legacy tiers Source_conf:", st_.value_counts().to_dict(), "| Target_conf:", tt_.value_counts().to_dict())
    n0, nl = E0.num_rows, L.num_rows; schema = E0.schema; sty = schema.field("Source_conf").type
    # --- edges
    Ex = (E0.append_column("Year_Basis", pa.array(["calendar_year_of_start_month"] * n0, pa.string()))
            .append_column("Source_conf_pre_legacy_tier", pa.nulls(n0, pa.string())).append_column("Target_conf_pre_legacy_tier", pa.nulls(n0, pa.string())))
    Lx = L
    pre_s, pre_t = L["Source_conf"].cast(pa.string()), L["Target_conf"].cast(pa.string())
    Lx = Lx.set_column(schema.get_field_index("Source_conf"), schema.field("Source_conf"), pa.array(st_.to_numpy(), pa.string()).cast(sty))
    Lx = Lx.set_column(schema.get_field_index("Target_conf"), schema.field("Target_conf"), pa.array(tt_.to_numpy(), pa.string()).cast(schema.field("Target_conf").type))
    Lx = (Lx.append_column("Year_Basis", pa.array(["academic_year_start"] * nl, pa.string())).append_column("Source_conf_pre_legacy_tier", pre_s)
            .append_column("Target_conf_pre_legacy_tier", pre_t))
    U = pa.concat_tables([Ex, Lx.select(Ex.schema.names)]).combine_chunks()
    pq.write_table(U, PD_ / "edges_full_final_v2.parquet", compression="zstd")
    pq.write_table(U.filter(pc.equal(U["Role"], "Student")), PD_ / "edges_student_final_v2.parquet", compression="zstd")
    # --- nodes
    N0 = pq.read_table(FP / "nodes_final.parquet"); NN = pq.read_table(LG / "nodes_new_eter_v2.parquet")
    N = pa.concat_tables([N0, NN.select(N0.schema.names).cast(N0.schema)]).combine_chunks()
    Ls = L.select(["Source_Node_ID", "Target_Node_ID", "Role"]).to_pandas()
    def ends(mask):
        return pd.concat([Ls.Source_Node_ID[mask], Ls.Target_Node_ID[mask]]).value_counts()
    cs_, cf_ = ends(Ls.Role == "Student"), ends(Ls.Role == "Staff"); nid = N["Node_ID"].to_pandas()
    a, b = nid.map(cs_).fillna(0).astype("int64").to_numpy(), nid.map(cf_).fillna(0).astype("int64").to_numpy()
    yr = N["Year"].to_pandas(); assert set(Ls.Role) <= {"Student", "Staff"} and int((a + b)[(yr == yr.max()).to_numpy()].sum()) == 2 * nl, "legacy endpoints do not reconcile with nodes"
    for nm, arr in (("legacy_endpoint_participants_student", a), ("legacy_endpoint_participants_staff", b), ("legacy_endpoint_participants", a + b)):
        N = N.append_column(nm, pa.array(arr, pa.int64()))
    pq.write_table(N, PD_ / "nodes_final_v2.parquet", compression="zstd")
    # --- byte-identical copies
    for src, dst in ((FP / "edges_zero_participant_rows_final.parquet", PD_ / "edges_zero_participant_rows_final_v2.parquet"),
                     (LG / "legacy_student_attributes_v1.parquet", PD_ / "legacy_student_attributes_final_v2.parquet"),
                     (LG / "legacy_staff_attributes_v1.parquet", PD_ / "legacy_staff_attributes_final_v2.parquet"),
                     (LG / "legacy_code_crosswalk_v3.parquet", PD_ / "legacy_code_crosswalk_final_v2.parquet")):
        shutil.copy2(src, dst); assert sha(src) == sha(dst)
    for p in sorted((FIN / "supporting").glob("*.parquet")):
        shutil.copy2(p, SUP / p.name); assert sha(p) == sha(SUP / p.name)
    print(f"  wrote release data files in {D}: nodes {N.num_rows:,} x {N.num_columns}, edges {U.num_rows:,} x {U.num_columns}")
