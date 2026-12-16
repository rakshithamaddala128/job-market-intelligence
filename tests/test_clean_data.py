import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from clean_data import (
    clean_global_jobs,
    clean_india_jobs,
    clean_lookup_table,
    find_india_file,
    keep_cleaned_jobs,
)


def india_raw():
    # Raw Naukri headers are Title Case with spaces and stray padding.
    return pd.DataFrame(
        {
            "Uniq Id": ["a", "a", "b", "c", "d"],
            " Job Title ": ["  Data Analyst ", "Data Analyst", "Tester", None, "Dev"],
            "Location": [" Pune", "Pune", "Delhi", "Mumbai", None],
        }
    )


def global_raw():
    return pd.DataFrame(
        {
            "job_id": [1, 1, 2, 3, 4, 5],
            "Title": [" Analyst ", "Analyst", "Dev", None, "QA", "Ops"],
            "Location": ["NY ", "NY", "SF", "LA", None, "TX"],
            "Description": ["d1", "d1", "d2", "d3", "d4", None],
        }
    )


def test_india_column_names_are_snake_case():
    cleaned = clean_india_jobs(india_raw())
    assert list(cleaned.columns) == ["uniq_id", "job_title", "location"]


def test_india_drops_duplicates_and_rows_missing_title_or_location():
    cleaned = clean_india_jobs(india_raw())
    # "a" appears twice (first kept), "c" has no title, "d" has no location.
    assert cleaned["uniq_id"].tolist() == ["a", "b"]


def test_india_strips_title_and_location():
    cleaned = clean_india_jobs(india_raw())
    assert cleaned["job_title"].tolist() == ["Data Analyst", "Tester"]
    assert cleaned["location"].tolist() == ["Pune", "Delhi"]


def test_india_input_is_not_modified():
    raw = india_raw()
    clean_india_jobs(raw)
    assert " Job Title " in raw.columns
    assert len(raw) == 5


def test_global_drops_duplicates_and_rows_missing_title_location_or_description():
    cleaned = clean_global_jobs(global_raw())
    # 1 is duplicated; 3 has no title, 4 no location, 5 no description.
    assert cleaned["job_id"].tolist() == [1, 2]
    assert list(cleaned.columns) == ["job_id", "title", "location", "description"]


def test_global_strips_title_and_location():
    cleaned = clean_global_jobs(global_raw())
    assert cleaned["title"].tolist() == ["Analyst", "Dev"]
    assert cleaned["location"].tolist() == ["NY", "SF"]


def test_keep_cleaned_jobs_drops_rows_for_removed_postings():
    jobs = pd.DataFrame({"job_id": [1, 2]})
    salaries = pd.DataFrame({"job_id": [1, 3, 2], "max_salary": [10, 20, 30]})
    kept = keep_cleaned_jobs(salaries, jobs)
    assert kept["job_id"].tolist() == [1, 2]
    assert kept["max_salary"].tolist() == [10, 30]


def test_lookup_table_attaches_names_and_drops_duplicates():
    jobs = pd.DataFrame({"job_id": [1, 2]})
    links = pd.DataFrame(
        {"job_id": [1, 1, 2, 9], "skill_abr": ["IT", "IT", "ENG", "IT"]}
    )
    names = pd.DataFrame(
        {"skill_abr": ["IT", "ENG"], "skill_name": ["Information Technology", "Eng"]}
    )
    cleaned = clean_lookup_table(links, names, "skill_abr", jobs)
    assert cleaned.to_dict("records") == [
        {"job_id": 1, "skill_abr": "IT", "skill_name": "Information Technology"},
        {"job_id": 2, "skill_abr": "ENG", "skill_name": "Eng"},
    ]


def test_lookup_table_keeps_codes_without_a_name():
    jobs = pd.DataFrame({"job_id": [1]})
    links = pd.DataFrame({"job_id": [1], "industry_id": [99]})
    names = pd.DataFrame({"industry_id": [1], "industry_name": ["Banking"]})
    cleaned = clean_lookup_table(links, names, "industry_id", jobs)
    assert len(cleaned) == 1
    assert pd.isna(cleaned["industry_name"].iloc[0])


def test_find_india_file_explains_missing_raw_data(tmp_path):
    (tmp_path / "india").mkdir()
    with pytest.raises(FileNotFoundError, match="Download the raw datasets"):
        find_india_file(tmp_path)


def test_find_india_file_returns_the_csv(tmp_path):
    india_dir = tmp_path / "india"
    india_dir.mkdir()
    (india_dir / "naukri.csv").write_text("uniq_id\n")
    (india_dir / "notes.txt").write_text("not data")
    assert find_india_file(tmp_path) == india_dir / "naukri.csv"
