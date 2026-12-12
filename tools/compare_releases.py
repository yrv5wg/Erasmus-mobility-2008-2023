"""Compare a rebuilt release with a reference release, parquet by parquet (schema, rows, cell-by-cell equality).
   python tools/compare_releases.py <reference_dir> <rebuilt_dir>
Exit 0 only if every common parquet file is identical in content (file bytes may differ across pyarrow versions)."""
import sys
from pathlib import Path
import pyarrow.parquet as pq

ref, new = Path(sys.argv[1]), Path(sys.argv[2]); bad = 0
for p in sorted(ref.rglob("*.parquet")):
    q = new / p.relative_to(ref)
    if not q.exists():
        print(f"[MISSING] {p.relative_to(ref)}"); bad += 1; continue
    a, b = pq.read_table(p), pq.read_table(q)
    if a.schema.names != b.schema.names:
        print(f"[SCHEMA ] {p.name}: columns differ", set(a.schema.names) ^ set(b.schema.names)); bad += 1; continue
    if a.num_rows != b.num_rows:
        print(f"[ROWS   ] {p.name}: {a.num_rows:,} vs {b.num_rows:,}"); bad += 1; continue
    diff = [c for c in a.schema.names if not a[c].equals(b[c])]
    if diff:
        print(f"[VALUES ] {p.name}: {len(diff)} column(s) differ: {diff[:8]}"); bad += 1
    else:
        print(f"[SAME   ] {p.name}  ({a.num_rows:,} x {a.num_columns})")
print("\nIDENTICAL" if not bad else f"\n{bad} file(s) differ")
sys.exit(1 if bad else 0)
