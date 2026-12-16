import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from build_learning_paths import (
    NEXT,
    START_HERE,
    add_relative_demand,
    learning_paths,
    role_skill_demand,
    tier,
)

CATEGORIES = pd.DataFrame(
    {
        "skill_name": ["SQL", "Python", "Excel", "Java", "Git"],
        "skill_category": [
            "Databases",
            "Programming",
            "Data Analytics",
            "Programming",
            "Developer Tools",
        ],
    }
)


def demand_table(prefix, rows, role_sizes):
    """Build a role_skill_demand-shaped table from (role, skill, count) rows."""
    table = pd.DataFrame(
        rows, columns=["role_category", "skill_name", f"{prefix}_job_count"]
    )
    table[f"{prefix}_postings"] = table["role_category"].map(role_sizes)
    table[f"{prefix}_demand_pct"] = (
        table[f"{prefix}_job_count"] / table[f"{prefix}_postings"] * 100
    ).round(2)
    return table


def view(paths, name, role):
    part = paths[(paths["view"] == name) & (paths["role_category"] == role)]
    return part.set_index("skill_name")


# role_skill_demand


def test_demand_counts_every_posting_in_the_role():
    jobs = pd.DataFrame({"id": [1, 2, 3, 4], "role": ["Data", "Data", "Data", "Data"]})
    skills = pd.DataFrame(
        {
            "id": [1, 2],
            "skill_name": ["SQL", "SQL"],
            "skill_category": ["Databases", "Databases"],
        }
    )
    result = role_skill_demand(skills, jobs, "id", "role", "india").iloc[0]
    # Postings 3 and 4 have no detected skill but still count in the total.
    assert result["india_postings"] == 4
    assert result["india_job_count"] == 2
    assert result["india_demand_pct"] == 50.0


def test_demand_counts_a_posting_once_per_skill():
    jobs = pd.DataFrame({"id": [1, 2], "role": ["Data", "Data"]})
    skills = pd.DataFrame(
        {
            "id": [1, 1],
            "skill_name": ["SQL", "SQL"],
            "skill_category": ["Databases", "Databases"],
        }
    )
    result = role_skill_demand(skills, jobs, "id", "role", "india").iloc[0]
    assert result["india_job_count"] == 1


def test_demand_is_per_role():
    jobs = pd.DataFrame({"id": [1, 2, 3], "role": ["Data", "Dev", "Dev"]})
    skills = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "skill_name": ["SQL", "SQL", "Java"],
            "skill_category": ["Databases", "Databases", "Programming"],
        }
    )
    result = role_skill_demand(skills, jobs, "id", "role", "india").set_index(
        ["role_category", "skill_name"]
    )
    assert result.loc[("Data", "SQL"), "india_demand_pct"] == 100.0
    assert result.loc[("Dev", "SQL"), "india_demand_pct"] == 50.0
    assert result.loc[("Dev", "Java"), "india_demand_pct"] == 50.0


def test_demand_ignores_skills_of_postings_without_a_role():
    jobs = pd.DataFrame({"id": [1], "role": ["Data"]})
    skills = pd.DataFrame(
        {
            "id": [1, 99],
            "skill_name": ["SQL", "Java"],
            "skill_category": ["Databases", "Programming"],
        }
    )
    result = role_skill_demand(skills, jobs, "id", "role", "india")
    assert result["skill_name"].tolist() == ["SQL"]


# add_relative_demand and tier


def test_relative_demand_scales_to_the_top_skill_in_each_role():
    table = pd.DataFrame(
        {
            "role_category": ["Data", "Data", "Dev", "Dev"],
            "skill_name": ["SQL", "Excel", "Java", "Git"],
            "india_demand_pct": [40.0, 10.0, 20.0, 5.0],
        }
    )
    result = add_relative_demand(table, "india")
    assert result["india_relative"].tolist() == [1.0, 0.25, 1.0, 0.25]


def test_relative_demand_is_zero_when_a_role_has_no_demand():
    table = pd.DataFrame(
        {
            "role_category": ["Data"],
            "skill_name": ["SQL"],
            "india_demand_pct": [0.0],
        }
    )
    assert add_relative_demand(table, "india")["india_relative"].tolist() == [0.0]


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (1.0, "Start here"),
        (START_HERE, "Start here"),
        (START_HERE - 0.001, "Next"),
        (NEXT, "Next"),
        (NEXT - 0.001, "Good to have"),
        (0.01, "Good to have"),
    ],
)
def test_tier_thresholds(score, expected):
    assert tier(score) == expected


# learning_paths


@pytest.fixture
def paths():
    india = demand_table(
        "india",
        [
            ("Data", "SQL", 20),
            ("Data", "Excel", 10),
            ("Data", "Python", 4),
            ("Other", "Excel", 50),
        ],
        {"Data": 100, "Other": 500},
    )
    global_ = demand_table(
        "global",
        [
            ("Data", "SQL", 60),
            ("Data", "Python", 60),
            ("Data", "Java", 12),
            ("Other", "Excel", 90),
        ],
        {"Data": 200, "Other": 900},
    )
    return learning_paths(india, global_, CATEGORIES)


def test_non_tech_roles_are_left_out(paths):
    assert "Other" not in set(paths["role_category"])


def test_each_market_view_uses_only_its_own_demand(paths):
    india = view(paths, "India", "Data")
    global_ = view(paths, "Global", "Data")
    assert india.index.tolist() == ["SQL", "Excel", "Python"]
    assert india["score"].tolist() == [1.0, 0.5, 0.2]
    # Excel is not detected globally, so it is not suggested for that market.
    assert global_.index.tolist() == ["Python", "SQL", "Java"]
    assert global_["score"].tolist() == [1.0, 1.0, 0.2]


def test_both_view_averages_relative_demand(paths):
    both = view(paths, "Both", "Data")
    # SQL: India 1.0, Global 1.0. Python: India 0.2, Global 1.0.
    # Excel: India 0.5, Global 0. Java: India 0, Global 0.2.
    assert both.index.tolist() == ["SQL", "Python", "Excel", "Java"]
    assert both["score"].tolist() == [1.0, 0.6, 0.25, 0.1]
    assert both["tier"].tolist() == ["Start here", "Start here", "Next", "Good to have"]


def test_bigger_global_percentages_do_not_outweigh_india(paths):
    # Global SQL is 30% and India SQL 20%; both are their role's top skill,
    # so both count as 1.0 rather than global counting for more.
    sql = view(paths, "Both", "Data").loc["SQL"]
    assert sql["global_demand_pct"] > sql["india_demand_pct"]
    assert sql["score"] == 1.0


def test_skill_missing_in_one_market_keeps_that_markets_role_size(paths):
    excel = view(paths, "Both", "Data").loc["Excel"]
    assert excel["global_job_count"] == 0
    assert excel["global_demand_pct"] == 0.0
    assert excel["global_postings"] == 200
    assert excel["india_postings"] == 100


def test_steps_are_numbered_from_one_in_order(paths):
    assert view(paths, "Both", "Data")["step"].tolist() == [1, 2, 3, 4]


def test_skill_categories_are_attached(paths):
    assert view(paths, "Both", "Data").loc["Java", "skill_category"] == "Programming"


def test_top_n_limits_skills_per_role():
    india = demand_table(
        "india",
        [("Data", s, 10 - i) for i, s in enumerate(["SQL", "Excel", "Python"])],
        {"Data": 100},
    )
    global_ = demand_table("global", [("Data", "SQL", 5)], {"Data": 100})
    result = learning_paths(india, global_, CATEGORIES, top_n=2)
    assert view(result, "India", "Data").index.tolist() == ["SQL", "Excel"]


def test_ties_are_ordered_by_name():
    india = demand_table(
        "india", [("Data", "SQL", 10), ("Data", "Excel", 10)], {"Data": 100}
    )
    global_ = demand_table("global", [("Data", "Git", 5)], {"Data": 100})
    result = learning_paths(india, global_, CATEGORIES)
    assert view(result, "India", "Data").index.tolist() == ["Excel", "SQL"]


def test_both_score_is_exact_at_halfway_values():
    # Excel: India 0.145, Global 0.150, average exactly 0.1475. Rounded to 3
    # decimals, pandas gave 0.148 and SQLite 0.147, so the order differed.
    india = demand_table(
        "india", [("Data", "SQL", 200), ("Data", "Excel", 29)], {"Data": 1000}
    )
    global_ = demand_table(
        "global",
        [("Data", "SQL", 2000), ("Data", "Excel", 300), ("Data", "Java", 592)],
        {"Data": 10000},
    )
    both = view(learning_paths(india, global_, CATEGORIES), "Both", "Data")
    assert both.loc["Excel", "score"] == 0.1475
    assert both.loc["Java", "score"] == 0.148
    assert both.index.tolist() == ["SQL", "Java", "Excel"]
