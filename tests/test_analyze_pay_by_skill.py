import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analyze_pay_by_skill import (
    annual_pay,
    bootstrap_interval,
    comparison_groups,
    experience_level,
    like_for_like_premium,
    pay_by_role_and_level,
    pay_by_skill,
    salary_sample,
    verdict,
)


def _jobs(**overrides):
    row = {
        "job_id": 1,
        "min_salary": 100_000.0,
        "med_salary": np.nan,
        "max_salary": 120_000.0,
        "pay_period": "YEARLY",
        "currency": "USD",
        "formatted_work_type": "Full-time",
        "formatted_experience_level": "Entry level",
        "role_category": "Software Development",
    }
    row.update(overrides)
    return pd.DataFrame([row])


def test_annual_pay_uses_midpoint_of_range():
    assert annual_pay(_jobs()).iloc[0] == 110_000


def test_annual_pay_prefers_stated_median():
    jobs = _jobs(min_salary=np.nan, max_salary=np.nan, med_salary=90_000.0)
    assert annual_pay(jobs).iloc[0] == 90_000


@pytest.mark.parametrize(
    "period, amount, expected",
    [
        ("HOURLY", 50, 104_000),  # 40 hours x 52 weeks
        ("WEEKLY", 2_000, 104_000),
        ("BIWEEKLY", 4_000, 104_000),
        ("MONTHLY", 8_000, 96_000),
    ],
)
def test_annual_pay_converts_pay_period(period, amount, expected):
    jobs = _jobs(pay_period=period, min_salary=amount, max_salary=amount)
    assert annual_pay(jobs).iloc[0] == expected


def test_experience_level_merges_small_levels_and_fills_missing():
    jobs = pd.DataFrame(
        {
            "formatted_experience_level": [
                "Internship",
                "Executive",
                "Mid-Senior level",
                None,
            ]
        }
    )
    assert experience_level(jobs).tolist() == [
        "Entry level",
        "Director",
        "Mid-Senior level",
        "Not stated",
    ]


@pytest.mark.parametrize(
    "overrides",
    [
        {"role_category": "Other"},  # not a tech posting
        {"currency": "EUR"},
        {"formatted_work_type": "Contract"},
        {"min_salary": 30.0, "max_salary": 35.0},  # hourly rate marked yearly
        {"min_salary": 2e6, "max_salary": 3e6},
        {"min_salary": np.nan, "max_salary": np.nan},  # no salary
    ],
)
def test_salary_sample_excludes_unusable_postings(overrides):
    assert salary_sample(_jobs(**overrides)).empty


def test_salary_sample_keeps_usable_posting():
    sample = salary_sample(_jobs())
    assert sample.to_dict("records") == [
        {
            "job_id": 1,
            "role_category": "Software Development",
            "level": "Entry level",
            "annual_pay": 110_000,
        }
    ]


def _sample(rows):
    """rows: (role, level, pay, has_skill)."""
    sample = pd.DataFrame(rows, columns=["role_category", "level", "annual_pay", "x"])
    sample.insert(0, "job_id", range(len(sample)))
    has_skill = sample.pop("x")
    return sample, has_skill


def test_like_for_like_removes_gap_explained_by_role():
    # Role B pays double role A, and the skill appears mostly in role B.
    # Within each role the skill makes no difference.
    rows = (
        [("A", "Entry level", 100, False)] * 9
        + [("A", "Entry level", 100, True)] * 1
        + [("B", "Entry level", 200, False)] * 5
        + [("B", "Entry level", 200, True)] * 9
    )
    sample, has_skill = _sample(rows)

    raw = (
        sample.loc[has_skill, "annual_pay"].median()
        / sample.loc[~has_skill, "annual_pay"].median()
        - 1
    )
    assert raw == 1.0  # looks like the skill doubles pay
    assert like_for_like_premium(comparison_groups(sample, has_skill)) == 0.0


def test_like_for_like_premium_within_one_group():
    rows = [("A", "Entry level", 100, False)] * 5 + [("A", "Entry level", 110, True)]
    sample, has_skill = _sample(rows)
    premium = like_for_like_premium(comparison_groups(sample, has_skill))
    assert premium == pytest.approx(0.10)


def test_groups_weighted_by_postings_with_skill():
    groups = [
        (np.array([120.0] * 3), np.array([100.0] * 5)),  # +20%, 3 postings
        (np.array([100.0]), np.array([100.0] * 5)),  # 0%, 1 posting
    ]
    expected = np.exp((3 * np.log(1.2) + 1 * np.log(1.0)) / 4) - 1
    assert like_for_like_premium(groups) == pytest.approx(expected)


def test_groups_without_enough_comparison_postings_are_skipped():
    rows = (
        [("A", "Entry level", 100, False)] * 5
        + [("A", "Entry level", 100, True)]
        + [("B", "Director", 100, False)] * 4  # too few without the skill
        + [("B", "Director", 300, True)]
        + [("C", "Associate", 100, False)] * 5  # nobody with the skill
    )
    sample, has_skill = _sample(rows)
    groups = comparison_groups(sample, has_skill)
    assert len(groups) == 1
    assert like_for_like_premium(groups) == 0.0


def test_bootstrap_interval_contains_estimate_and_is_repeatable():
    rng = np.random.default_rng(0)
    groups = [
        (rng.normal(120, 10, 40), rng.normal(100, 10, 200)),
        (rng.normal(150, 10, 20), rng.normal(140, 10, 100)),
    ]
    estimate = like_for_like_premium(groups)
    first = bootstrap_interval(groups, np.random.default_rng(1), samples=300)
    second = bootstrap_interval(groups, np.random.default_rng(1), samples=300)

    assert first == second
    assert first[0] < estimate < first[1]
    assert first[0] > 0  # a 10-20% gap with this many postings is clear


def test_bootstrap_interval_is_exact_when_pay_does_not_vary():
    groups = [(np.array([110.0] * 4), np.array([100.0] * 6))]
    low, high = bootstrap_interval(groups, np.random.default_rng(0), samples=50)
    assert low == pytest.approx(0.10)
    assert high == pytest.approx(0.10)


@pytest.mark.parametrize(
    "low, high, expected",
    [
        (0.02, 0.10, "Higher pay"),
        (-0.10, -0.01, "Lower pay"),
        (-0.05, 0.05, "No clear difference"),
        (0.0, 0.05, "No clear difference"),
    ],
)
def test_verdict(low, high, expected):
    assert verdict(low, high) == expected


def _skill_example():
    rng = np.random.default_rng(3)
    pay = rng.normal(100_000, 5_000, 80)
    sample = pd.DataFrame(
        {
            "job_id": range(80),
            "role_category": "Data Analytics",
            "level": "Entry level",
            "annual_pay": pay,
        }
    )
    # Spark: in the 40 best-paid postings; SQL: in every other posting;
    # Rare: too few postings to report.
    best_paid = sample.nlargest(40, "annual_pay")["job_id"]
    skills = pd.concat(
        [
            pd.DataFrame({"job_id": best_paid, "skill_name": "Spark"}),
            pd.DataFrame({"job_id": range(0, 80, 2), "skill_name": "SQL"}),
            pd.DataFrame({"job_id": [1, 2], "skill_name": "Rare"}),
            pd.DataFrame({"job_id": [999] * 50, "skill_name": "Unsalaried"}),
        ]
    )
    return sample, skills


def test_pay_by_skill_reports_skills_with_enough_postings():
    sample, skills = _skill_example()
    table = pay_by_skill(sample, skills, min_postings=30).set_index("skill_name")

    assert sorted(table.index) == ["SQL", "Spark"]
    assert table.loc["Spark", "postings_with_salary"] == 40
    assert table.loc["Spark", "verdict"] == "Higher pay"
    assert table.loc["Spark", "like_for_like_premium_pct"] > 0
    assert table.index[0] == "Spark"  # sorted by premium, highest first


def test_pay_by_skill_is_repeatable():
    sample, skills = _skill_example()
    first = pay_by_skill(sample, skills, min_postings=30)
    second = pay_by_skill(sample, skills, min_postings=30)
    pd.testing.assert_frame_equal(first, second)


def test_pay_by_role_and_level_hides_small_groups():
    sample = pd.DataFrame(
        {
            "role_category": ["A"] * 3 + ["B"],
            "level": ["Entry level"] * 4,
            "annual_pay": [90_000, 100_000, 110_000, 500_000],
        }
    )
    table = pay_by_role_and_level(sample, min_postings=2)
    assert table.to_dict("records") == [
        {
            "role_category": "A",
            "level": "Entry level",
            "postings": 3,
            "median_pay": 100_000,
        }
    ]
