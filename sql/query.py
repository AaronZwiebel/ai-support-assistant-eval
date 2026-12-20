"""
Run a .sql file (or a single query) against an SQLite database and print the results.

    python sql/query.py sql/analysis.sql             (uses sql/eval.db)
    python sql/query.py "SELECT COUNT(*) FROM scores_v1"
    python sql/query.py my_queries.sql --db other.db

Statements are split on ';', so don't put semicolons inside comments.
"""
import argparse
import sqlite3
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("sql", help="a .sql file or a single query in quotes")
parser.add_argument("--db", default=str(Path(__file__).resolve().parent / "eval.db"))
args = parser.parse_args()

path = Path(args.sql)
text = path.read_text(encoding="utf-8") if path.suffix == ".sql" and path.exists() else args.sql
con = sqlite3.connect(args.db)

for stmt in (s.strip() for s in text.split(";")):
    lines = [l for l in stmt.splitlines() if l.strip() and not l.strip().startswith("--")]
    if not lines:
        continue
    print("\n>> " + " ".join(l.strip() for l in lines)[:100])
    cur = con.execute(stmt)
    if cur.description:
        print(" | ".join(d[0] for d in cur.description))
        for row in cur.fetchall():
            print(" | ".join("" if v is None else str(v) for v in row))
