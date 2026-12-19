import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from classify_india_roles import classify_job, clean_text


def classify(title, functional_area="", role_category=""):
    """classify_job takes a row; a dict has the same .get interface."""
    return classify_job(
        {
            "job_title": title,
            "functional_area": functional_area,
            "role_category": role_category,
        }
    )


def test_clean_text_lowercases_and_collapses_spaces():
    assert clean_text("  Senior   DATA\tAnalyst ") == "senior data analyst"


def test_clean_text_turns_missing_into_empty_string():
    assert clean_text(None) == ""
    assert clean_text(float("nan")) == ""


@pytest.mark.parametrize("title", ["", None, "   "])
def test_missing_title_is_other_and_needs_review(title):
    assert classify(title) == ("Other", True)


@pytest.mark.parametrize(
    "title",
    [
        "Sales Manager - Data Analytics",
        "Pre-Sales Consultant - Cloud",
        "Recruiter - IT Hiring",
        "Graphic Designer",
        "Data Entry Operator",
        "Call Center Executive - Technical Support",
    ],
)
def test_non_it_job_families_are_other_even_with_tech_words(title):
    assert classify(title) == ("Other", False)


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Data Scientist", ("AI & Machine Learning", False)),
        ("Senior Machine Learning Engineer", ("AI & Machine Learning", False)),
        ("NLP Engineer", ("AI & Machine Learning", False)),
        ("Manager - Machine Learning", ("AI & Machine Learning", True)),
        ("Machine Learning Trainer", ("Other", True)),
        ("QA Engineer", ("Quality Assurance", False)),
        ("Selenium Automation Tester", ("Quality Assurance", False)),
        ("DevOps Engineer", ("IT & Infrastructure", False)),
        ("Network Engineer", ("IT & Infrastructure", False)),
        ("Desktop Engineer", ("IT & Infrastructure", True)),
        ("Data Analyst", ("Data Analytics", False)),
        ("Hadoop Developer", ("Data Analytics", False)),
        ("Lead Data Engineer", ("Data Analytics", True)),
        ("Software Engineer", ("Software Development", False)),
        ("Java Developer", ("Software Development", False)),
        ("Full Stack Developer", ("Software Development", False)),
    ],
)
def test_role_families(title, expected):
    assert classify(title) == expected


def test_title_matching_ignores_case_and_spacing():
    assert classify("  DATA   scientist ") == ("AI & Machine Learning", False)


def test_ai_is_checked_before_qa():
    # A title can match several families; the first family in order wins.
    assert classify("Test Engineer - Machine Learning")[0] == "AI & Machine Learning"


def test_ai_title_in_a_medical_area_is_other_and_needs_review():
    result = classify(
        "Machine Learning Engineer", functional_area="Medical, Healthcare"
    )
    assert result == ("Other", True)


def test_qa_title_in_manufacturing_is_other_unless_it_is_software_testing():
    assert classify("Quality Analyst", "Production, Manufacturing") == ("Other", True)
    assert classify("Software Test Engineer", "Production, Manufacturing") == (
        "Quality Assurance",
        False,
    )


def test_bpo_technical_support_is_other_unless_the_title_is_technical():
    assert classify("Technical Support", "ITES, BPO, KPO") == ("Other", True)
    assert classify("Technical Support - Network", "ITES, BPO, KPO") == (
        "IT & Infrastructure",
        True,
    )


def test_infra_title_in_sales_is_other_unless_clearly_infrastructure():
    assert classify("Help Desk Executive", "Sales, Retail") == ("Other", True)
    assert classify("System Administrator", "Sales, Retail") == (
        "IT & Infrastructure",
        False,
    )


def test_analytics_title_in_pre_sales_is_other():
    assert classify("Data Analyst", "Pre-Sales") == ("Other", True)


def test_software_engineer_in_manufacturing_stays_software_but_needs_review():
    assert classify("Software Engineer", "Engineering Design, R&D") == (
        "Software Development",
        True,
    )


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Mainframe Consultant", ("Other", True)),
        ("SAP Consultant", ("Other", True)),
        ("Office Assistant", ("Other", False)),
        ("Chartered Accountant", ("Other", False)),
    ],
)
def test_unmatched_titles_are_other_and_tech_sounding_ones_need_review(title, expected):
    assert classify(title) == expected


def test_role_category_is_used_as_metadata():
    # The BPO signal can come from role_category as well as functional_area.
    assert classify("Technical Support", role_category="Voice") == ("Other", True)
