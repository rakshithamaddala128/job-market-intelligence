"""Run the SQL queries in this folder against the processed data.

Loads the CSV files from data/processed/ into an in-memory SQLite database
(SQLite comes with Python, so nothing extra is installed), using the tables
in schema.sql, then runs a query file.

Usage:
    python sql/run_sql.py                      # list the queries
    python sql/run_sql.py 02_skill_demand_tech # run one, print the result
"""

import sqlite3
import sys
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parent
DATA = SQL_DIR.parent / "data" / "processed"

# Table name -> (CSV file, {CSV column: table column}).
TABLES = {
    "india_jobs": (
        "india_jobs_classified.csv",
        {
            "uniq_id": "uniq_id",
            "job_title": "job_title",
            "role_category_standard": "role_category_standard",
            "functional_area": "functional_area",
        },
    ),
    "global_jobs": (
        "global_jobs_classified.csv",
        {"job_id": "job_id", "title": "title", "role_category": "role_category"},
    ),
    "india_skills": (
        "india_skills_extracted.csv",
        {
            "uniq_id": "uniq_id",
            "skill_name": "skill_name",
            "skill_category": "skill_category",
        },
    ),
    "global_skills": (
        "global_skills_extracted.csv",
        {"job_id": "job_id", "skill_name": "skill_name", "category": "skill_category"},
    ),
}


def query_names():
    """Query files in this folder, without the .sql suffix, in order."""
    return sorted(p.stem for p in SQL_DIR.glob("[0-9][0-9]_*.sql"))


def connect(data_dir=DATA):
    """In-memory database with every table loaded and constraints checked."""
    conn = sqlite3.connect(":memory:")
    # SQLite checks foreign keys only when asked to.
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))

    # Jobs first, so the skills tables' foreign keys find their postings.
    for table, (filename, columns) in TABLES.items():
        frame = pd.read_csv(Path(data_dir) / filename, usecols=list(columns))
        frame = frame.rename(columns=columns)[list(columns.values())]
        frame.to_sql(table, conn, if_exists="append", index=False)
    conn.commit()
    return conn


def run_query(conn, name):
    """Run one query file by name (e.g. "01_market_summary")."""
    name = name.removesuffix(".sql")
    # Only the known files in this folder can be run, never an arbitrary path.
    if name not in query_names():
        raise ValueError(f"Unknown query {name!r}. Choose from: {query_names()}")
    sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    return pd.read_sql_query(sql, conn)


def main():
    if len(sys.argv) < 2:
        print("Queries:")
        for name in query_names():
            print(f"  {name}")
        print("\nRun one with: python sql/run_sql.py <query>")
        return

    try:
        conn = connect()
        result = run_query(conn, sys.argv[1])
    except (ValueError, FileNotFoundError, sqlite3.Error) as error:
        print(f"Error: {error}")
        sys.exit(1)

    with pd.option_context("display.max_rows", 200, "display.width", 200):
        print(result.to_string(index=False))


if __name__ == "__main__":
    main()
