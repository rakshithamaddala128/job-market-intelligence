import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from classify_job_roles import classify_role


@pytest.mark.parametrize(
    "title",
    [
        "Audit Manager",
        "Internal Audit Manager",
        "Corporate Credit Manager",
        "Unit Manager (RN)",
        "Pit Manager",
        "Transit Manager",
        "Senior Premium Audit Specialist | Remote",
        "Credit Support Specialist",
    ],
)
def test_short_keywords_do_not_match_inside_other_words(title):
    # "it manager" / "it specialist" / "it support" used to match inside
    # "audit manager", "credit manager", "unit manager", etc.
    assert classify_role(title) == "Other"


@pytest.mark.parametrize(
    "title, expected",
    [
        ("IT Manager", "IT & Infrastructure"),
        ("IT Support Specialist", "IT & Infrastructure"),
        ("Senior IT Project Manager", "IT & Infrastructure"),
        ("Network Engineer", "IT & Infrastructure"),
        ("Senior Data Analyst", "Data Analytics"),
        ("Data Scientist", "AI & Machine Learning"),
        ("Backend Engineer (Remote)", "Software Development"),
        ("Front-End Developer", "Software Development"),
        ("QA Engineer", "Quality Assurance"),
    ],
)
def test_common_titles(title, expected):
    assert classify_role(title) == expected


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Software Engineering Manager", "Software Development"),
        ("Data Scientists", "AI & Machine Learning"),
        ("Data Engineering Lead", "Data Analytics"),
        ("Technical Leader", "Software Development"),
        ("Senior Director, Software Architecture", "Software Development"),
        ("Network Engineering Internship", "IT & Infrastructure"),
        ("technical supporters", "IT & Infrastructure"),
    ],
)
def test_word_endings_still_match(title, expected):
    assert classify_role(title) == expected


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Sr. GenAI Engineer", "AI & Machine Learning"),
        ("Lead BigData Engineer (Scala)", "Data Analytics"),
        ("ASP.NET Developer", "Software Development"),
    ],
)
def test_keywords_joined_to_other_words(title, expected):
    assert classify_role(title) == expected


@pytest.mark.parametrize(
    "title, expected",
    [
        # Would be captured by "data engineer" (Data Analytics) without override.
        ("Cybersecurity Data Engineer", "IT & Infrastructure"),
        # Would be captured by "business systems analyst" without override.
        ("ServiceNow Technical Business Systems Analyst", "IT & Infrastructure"),
        # Would be captured by "sql developer" (Data Analytics) without override.
        ("Oracle PL/SQL Developer", "Software Development"),
        ("Product Compliance QA Engineer", "Other"),
    ],
)
def test_overrides_win_over_earlier_categories(title, expected):
    assert classify_role(title) == expected


@pytest.mark.parametrize("title", [None, float("nan"), "", "   "])
def test_missing_or_blank_title_is_other(title):
    assert classify_role(title) == "Other"


def test_case_and_whitespace_are_ignored():
    assert classify_role("  SOFTWARE ENGINEER  ") == "Software Development"
