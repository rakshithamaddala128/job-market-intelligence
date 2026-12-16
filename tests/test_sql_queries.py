"""The SQL queries in sql/ must give the same results as the Python pipeline.

Each query is run against the processed data and compared with the CSV the
pipeline wrote. Percentages may differ by one in the last decimal place,
because SQLite and pandas round halves differently.
"""

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"
sys.path.insert(0, str(PROJECT_DIR / "sql"))

from run_sql import SQL_DIR, connect, query_names, run_query

PCT_TOLERANCE = 0.011  # one step in the second decimal place
SCORE_TOLERANCE = 0.0011  # one step in the third decimal place


@pytest.fixture(scope="module")
def conn():
    connection = connect()
    yield connection
    connection.close()


def empty_database():
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    return connection


def pipeline_by_market(csv_name, key):
    """Pipeline tech columns in the same long shape as the SQL output."""
    wide = pd.read_csv(DATA / csv_name)
    parts = []
    for market, prefix in [("India", "india_tech"), ("Global", "global_tech")]:
        part = wide[wide[f"{prefix}_job_count"] > 0]
        parts.append(
            pd.DataFrame(
                {
                    "market": market,
                    key: part[key],
                    "job_count": part[f"{prefix}_job_count"],
                    "demand_pct": part[f"{prefix}_demand_pct"],
                    "rank": part[f"{prefix}_rank"].astype(int),
                }
            )
        )
    return pd.concat(parts, ignore_index=True)


def assert_demand_matches(sql_result, pipeline, key):
    merged = sql_result.merge(
        pipeline, on=["market", key], how="outer", suffixes=("_sql", "_py")
    )
    missing = merged[merged.isna().any(axis=1)]
    assert missing.empty, f"rows in only one result:\n{missing}"
    assert (merged["job_count_sql"] == merged["job_count_py"]).all()
    assert (merged["rank_sql"] == merged["rank_py"]).all()
    gap = (merged["demand_pct_sql"] - merged["demand_pct_py"]).abs()
    assert gap.max() <= PCT_TOLERANCE


# Queries vs pipeline


def test_market_summary_matches_pipeline(conn):
    sql_result = run_query(conn, "01_market_summary")
    pipeline = pd.read_csv(DATA / "market_summary.csv")
    pd.testing.assert_frame_equal(sql_result, pipeline, check_dtype=False)


def test_skill_demand_matches_pipeline(conn):
    sql_result = run_query(conn, "02_skill_demand_tech")
    pipeline = pipeline_by_market("india_global_skill_comparison.csv", "skill_name")
    assert_demand_matches(
        sql_result.drop(columns="skill_category"), pipeline, "skill_name"
    )


def test_category_demand_matches_pipeline(conn):
    sql_result = run_query(conn, "03_category_demand_tech")
    pipeline = pipeline_by_market(
        "india_global_category_comparison.csv", "skill_category"
    )
    assert_demand_matches(sql_result, pipeline, "skill_category")


def test_role_skill_order_matches_pipeline(conn):
    sql_result = run_query(conn, "04_role_skill_order")
    pipeline = pd.read_csv(DATA / "role_learning_paths.csv")
    keys = ["role_category", "view", "step"]
    merged = sql_result.merge(
        pipeline, on=keys, how="outer", suffixes=("_sql", "_py"), indicator=True
    )
    assert (merged["_merge"] == "both").all(), "different number of steps"
    for column in ["skill_name", "skill_category", "tier"]:
        differs = merged[merged[f"{column}_sql"] != merged[f"{column}_py"]]
        assert differs.empty, f"{column} differs:\n{differs[keys]}"
    gap = (merged["score_sql"] - merged["score_py"]).abs()
    assert gap.max() <= SCORE_TOLERANCE


# Schema constraints


def test_schema_rejects_a_duplicate_posting():
    db = empty_database()
    db.execute("INSERT INTO global_jobs VALUES (1, 'Data Analyst', 'Data Analytics')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO global_jobs VALUES (1, 'Analyst', 'Data Analytics')")


def test_schema_rejects_a_skill_for_an_unknown_posting():
    db = empty_database()
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO global_skills VALUES (99, 'SQL', 'Databases')")


def test_schema_rejects_a_missing_role():
    db = empty_database()
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO global_jobs VALUES (1, 'Data Analyst', NULL)")


def test_india_tech_area_match_is_case_sensitive():
    # LIKE would also match "it software"; GLOB does not.
    db = empty_database()
    db.executemany(
        "INSERT INTO india_jobs VALUES (?, ?, 'Other', ?)",
        [
            ("a", "Developer", " IT Software - Application Programming"),
            ("b", "Clerk", "it software lowercase"),
            ("c", "Sales", "Sales , Retail"),
        ],
    )
    summary = run_query(db, "01_market_summary").set_index("market")
    assert summary.loc["India", "tech_postings"] == 1


# Runner


def test_query_names_lists_only_numbered_query_files():
    names = query_names()
    assert names == sorted(names)
    assert "schema" not in names
    assert all(name[:2].isdigit() for name in names)


@pytest.mark.parametrize("name", ["../README", "schema", "missing_query"])
def test_unknown_query_names_are_refused(conn, name):
    with pytest.raises(ValueError, match="Unknown query"):
        run_query(conn, name)


def test_query_name_may_include_the_suffix(conn):
    assert len(run_query(conn, "01_market_summary.sql")) == 2
