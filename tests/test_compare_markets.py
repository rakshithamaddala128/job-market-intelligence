import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from compare_markets import compare, is_global_tech, is_india_tech, market_presence


def test_india_tech_uses_role_or_it_functional_area():
    jobs = pd.DataFrame(
        {
            "role_category_standard": [
                "Software Development",
                "Other",
                "Other",
                "Other",
            ],
            "functional_area": [
                "Sales , Retail",
                "IT Software - Application Programming , Maintenance",
                " IT Software - Mobile",
                "IT Hardware , Technical Support , Telecom Engineering",
            ],
        }
    )
    assert is_india_tech(jobs).tolist() == [True, True, True, False]


def test_india_tech_handles_missing_functional_area():
    jobs = pd.DataFrame(
        {"role_category_standard": ["Other"], "functional_area": [None]}
    )
    assert is_india_tech(jobs).tolist() == [False]


def test_global_tech_uses_role_only():
    jobs = pd.DataFrame({"role_category": ["Data Analytics", "Other"]})
    assert is_global_tech(jobs).tolist() == [True, False]


def _example():
    india_skills = pd.DataFrame(
        {"uniq_id": ["a", "a", "b", "c"], "skill_name": ["SQL", "Java", "SQL", "Excel"]}
    )
    global_skills = pd.DataFrame(
        {"job_id": [1, 2, 2, 3], "skill_name": ["SQL", "SQL", "Python", "Excel"]}
    )
    # India: 4 postings, tech = a, b. Global: 5 postings, tech = 1, 2.
    return compare(
        india_skills,
        global_skills,
        "skill_name",
        india_total=4,
        global_total=5,
        india_tech_ids={"a", "b"},
        global_tech_ids={1, 2},
    ).set_index("skill_name")


def test_demand_over_all_and_tech_postings():
    table = _example()

    assert table.loc["SQL", "india_job_count"] == 2
    assert table.loc["SQL", "india_demand_pct"] == 50.0  # 2 of 4
    assert table.loc["SQL", "india_tech_demand_pct"] == 100.0  # 2 of 2 tech
    assert table.loc["SQL", "global_demand_pct"] == 40.0  # 2 of 5
    assert table.loc["SQL", "global_tech_demand_pct"] == 100.0  # 2 of 2 tech

    # Excel is only in non-tech postings.
    assert table.loc["Excel", "india_tech_job_count"] == 0
    assert table.loc["Excel", "india_tech_demand_pct"] == 0.0


def test_gaps_are_india_minus_global():
    table = _example()
    assert table.loc["SQL", "demand_gap_percentage_points"] == 10.0
    assert table.loc["SQL", "tech_demand_gap_percentage_points"] == 0.0


def test_skills_missing_from_one_market_get_zero_and_no_rank():
    table = _example()
    assert table.loc["Python", "india_job_count"] == 0
    assert pd.isna(table.loc["Python", "india_rank"])
    assert table.loc["Java", "global_job_count"] == 0
    assert pd.isna(table.loc["Java", "global_rank"])


def test_rank_one_is_most_demanded_and_ties_share_rank():
    table = _example()
    assert table.loc["SQL", "global_rank"] == 1
    assert table.loc["Python", "global_rank"] == 2
    assert table.loc["Excel", "global_rank"] == 2  # tie with Python


def test_market_presence():
    assert (
        market_presence({"india_job_count": 1, "global_job_count": 3}) == "Both Markets"
    )
    assert (
        market_presence({"india_job_count": 2, "global_job_count": 0}) == "India Only"
    )
    assert (
        market_presence({"india_job_count": 0, "global_job_count": 5}) == "Global Only"
    )
