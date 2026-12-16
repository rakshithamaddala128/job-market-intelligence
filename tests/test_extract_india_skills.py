import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from extract_india_skills import (
    SKILL_COLUMNS,
    build_alias_lookup,
    category_demand,
    extract_skills,
    normalize,
    skill_demand,
)

TAXONOMY = pd.DataFrame(
    {
        "skill_name": ["Python", "C++", "C#", "Machine Learning", "SQL"],
        "category": ["Programming", "Programming", "Programming", "AI", "Database"],
        "aliases": ["Python|python3", "C++|cpp", "C#", "ML|machine-learning", "SQL"],
    }
)
LOOKUP = build_alias_lookup(TAXONOMY)


def job(uniq_id, key_skills, role="Software Development"):
    return {
        "uniq_id": uniq_id,
        "job_title": f"Job {uniq_id}",
        "role_category_standard": role,
        "key_skills": key_skills,
        "location": "Pune",
    }


def extracted_skills(*jobs):
    return extract_skills(pd.DataFrame(list(jobs)), LOOKUP)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("  Python ", "python"),
        ("C++", "c++"),
        ("C#", "c#"),
        (".NET", ".net"),
        ("Machine-Learning", "machine learning"),
        ("SQL / PL-SQL", "sql pl sql"),
        ("Data   Analysis", "data analysis"),
    ],
)
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_lookup_includes_skill_name_and_every_alias():
    assert LOOKUP["python"] == ("Python", "Programming")
    assert LOOKUP["python3"] == ("Python", "Programming")
    assert LOOKUP["cpp"] == ("C++", "Programming")
    assert LOOKUP["machine learning"] == ("Machine Learning", "AI")
    assert LOOKUP["ml"] == ("Machine Learning", "AI")


def test_tags_match_aliases_after_normalising():
    result = extracted_skills(job("j1", " python3 | C++|machine-learning "))
    assert result["skill_name"].tolist() == ["Python", "C++", "Machine Learning"]
    assert result["skill_category"].tolist() == ["Programming", "Programming", "AI"]


def test_a_tag_must_equal_an_alias_not_just_contain_it():
    # Tags are whole skills, so "Python Developer" is not the skill Python.
    result = extracted_skills(job("j1", "Python Developer|SQL Server DBA"))
    assert result.empty


def test_same_skill_counts_once_per_job():
    result = extracted_skills(job("j1", "Python|python3|PYTHON"))
    assert result["skill_name"].tolist() == ["Python"]


def test_c_plus_plus_and_c_sharp_stay_different():
    result = extracted_skills(job("j1", "C++|C#"))
    assert result["skill_name"].tolist() == ["C++", "C#"]


def test_jobs_without_tags_are_skipped():
    result = extracted_skills(job("j1", None), job("j2", "SQL"))
    assert result["uniq_id"].tolist() == ["j2"]


def test_output_columns_and_job_details():
    result = extracted_skills(job("j1", "SQL", role="Data Analytics"))
    assert list(result.columns) == SKILL_COLUMNS
    row = result.iloc[0]
    assert row["job_title"] == "Job j1"
    assert row["role_category_standard"] == "Data Analytics"
    assert row["location"] == "Pune"


def test_no_matches_gives_empty_table_with_columns():
    result = extracted_skills(job("j1", "Communication|Teamwork"))
    assert result.empty
    assert list(result.columns) == SKILL_COLUMNS


def test_skill_demand_counts_postings_and_share():
    extracted = extracted_skills(
        job("j1", "Python|SQL"), job("j2", "Python"), job("j3", "Python")
    )
    demand = skill_demand(extracted, total_jobs=4)
    assert demand["skill_name"].tolist() == ["Python", "SQL"]
    assert demand["job_count"].tolist() == [3, 1]
    assert demand["demand_percentage"].tolist() == [75.0, 25.0]


def test_skill_demand_rounds_to_two_decimals():
    extracted = extracted_skills(job("j1", "SQL"))
    demand = skill_demand(extracted, total_jobs=3)
    assert demand["demand_percentage"].iloc[0] == 33.33


def test_category_demand():
    extracted = extracted_skills(
        job("j1", "Python|C++|SQL"), job("j2", "Python"), job("j3", "ML")
    )
    demand = category_demand(extracted, total_jobs=4).set_index("skill_category")
    programming = demand.loc["Programming"]
    assert programming["skill_matches"] == 3
    assert programming["unique_jobs"] == 2
    assert programming["unique_skills"] == 2
    assert programming["job_coverage_percentage"] == 50.0
    assert demand.index.tolist()[0] == "Programming"
