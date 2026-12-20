"""
Build eval.db (SQLite) from the score CSVs in results/, so the queries in
analysis.sql can be run.

From the repo's top folder:
    python sql/load_results.py

Safe to re-run: it rebuilds every table from the CSVs each time.
Uses only Python's built-in csv and sqlite3 modules.
"""
import csv
import re
import sqlite3
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "results"
DB = Path(__file__).resolve().parent / "eval.db"

TABLES = {
    "scores_v1": "scores_v1.csv",        # my hand scores, v1 prompt
    "scores_v2": "scores_v2.csv",        # my hand scores, v2 prompt
    "ai_scorer_v1": "ai_scorer_v1.csv",  # independent AI second scorer, v1
    "ai_scorer_v2": "ai_scorer_v2.csv",  # independent AI second scorer, v2
}


def clean(name):
    """'Send as-is?' -> send_as_is, 'Q#' -> q, 'Hand off?' -> hand_off"""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


con = sqlite3.connect(DB)
for table, filename in TABLES.items():
    with open(RESULTS / filename, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    headers = [clean(h) for h in rows[0]]
    data = [(r + [""] * len(headers))[:len(headers)] for r in rows[1:] if any(r)]
    con.execute(f'DROP TABLE IF EXISTS "{table}"')
    con.execute(f'CREATE TABLE "{table}" ({", ".join(chr(34) + h + chr(34) + " TEXT" for h in headers)})')
    con.executemany(f'INSERT INTO "{table}" VALUES ({", ".join("?" * len(headers))})', data)
    print(f"{table:<13} {len(data):>3} rows")
con.commit()
con.close()
print(f"Built {DB}")
