import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from extract_skills import (
    MAX_COMPANY_SECTION,
    alias_pattern,
    build_matchers,
    company_sections,
    extract,
    load_jobs,
    profile_sentences,
    remove_company_text,
)

TAXONOMY = pd.read_csv(
    Path(__file__).resolve().parent.parent / "data" / "processed" / "skill_taxonomy.csv"
)
MATCHERS = {m.skill_name: m for m in build_matchers(TAXONOMY)}


def found(skill, text):
    return MATCHERS[skill].found_in(text)


@pytest.mark.parametrize(
    "skill, text",
    [
        (
            "Excel",
            "Proficiency with Microsoft Office (Outlook, Word, Excel, PowerPoint).",
        ),
        ("Excel", "Strong knowledge of MS Excel and pivot tables."),
        ("Excel", "Knowledge of Excel at an intermediate level (e.g., pivot tables)."),
        ("Excel", "Ability to use Excel at a proficient level."),
        ("Excel", "Advanced microsoft excel skills required."),
        ("Excel", "Advanced skills in excel (Pivot tables, v-lookups)."),
        ("Excel", "Proven ability of data analysis in excel utilizing formulas."),
        (
            "Excel",
            "Experience using Microsoft Word and Excel in a professional capacity.",
        ),
        ("React", "Build frontends in React & TypeScript."),
        ("React", "Leverage Node.js and React to craft clean, maintainable code."),
        ("Java", "Languages such as Java, C#, or Python."),
        ("Java", "MUST SKILLS: JAVA, SPRING BOOT"),
        ("Java", "Skills: Python, Flask, REST API, Core java, Flyway."),
        ("Java", "Troubleshoot enterprise java applications end to end."),
        ("Windows", "Experience supporting Windows 10 and MS Office."),
        ("LAN", "Advanced knowledge of LAN/WAN technologies."),
        ("Networking", "Familiarity with best practices for networking and security."),
        ("Networking", "Knowledge of TCP/IP networking and routing."),
        (
            "Networking",
            "Working understanding of networking, request/response and REST APIs.",
        ),
        ("Networking", "Work with support teams, TAC, and networking teams."),
        ("Networking", "Knowledge of Networking Equipment Providers (NEPs)."),
        ("Apache Spark", "Experience with Django, Hadoop, Spark and Kubernetes."),
        ("Apache Spark", "Experience with Apache Spark."),
        ("Palo Alto Networks", "Design and management of Palo Alto firewalls."),
        ("Palo Alto Networks", "Customer Support organization at Palo Alto Networks."),
        (
            "Palo Alto Networks",
            "Experience with Cisco Firepower and Palo Alto security services.",
        ),
        ("Palo Alto Networks", 'Certifications: CCNP OR JUNIPER OR "PALO ALTO" OR F5.'),
        ("Statistics", "Degree in Mathematics, Statistics, or a related field."),
        ("Agile", "Experience with Agile methodologies like Scrum or Kanban."),
        ("Agile", "Executing in an evolving agile environment."),
        ("Git", "Build tools such as Git, Maven, and Jenkins."),
        ("Git", "Tools: GIT, Jenkins, JIRA."),
        ("Python", "Experience with python scripting."),
    ],
)
def test_real_skill_mentions_are_found(skill, text):
    assert found(skill, text)


@pytest.mark.parametrize(
    "skill, text",
    [
        ("Excel", "You'll have the support to excel at work."),
        ("Excel", "Excel in a dynamic environment."),
        ("Excel", "Excel at communicating ideas to team members."),
        ("Excel", "Capability to excel in a fast-paced, high-energy setting."),
        ("Excel", "Team oriented with the ability to excel independently."),
        ("Excel", "Located in Baltimore, we excel in advanced technologies."),
        ("Excel", "To excel in this role, you should possess 5 years of experience."),
        ("Excel", "You'll excel here if you love solving problems."),
        ("React", "Ability to react under pressure."),
        ("React", "React calmly and professionally in emergencies."),
        ("React", "React and respond to emergencies as appropriate."),
        ("Windows", "Spot cleaning of walls, doors and windows."),
        ("Windows", "Installer of Windows and Doors for new homes."),
        ("LAN", "Meet our team lead, Lan Nguyen."),
        ("Networking", "Opportunities for travel and networking with stakeholders."),
        ("Networking", "Good communication and networking skills."),
        ("Apache Spark", "We spark ideas that lead to positive impact."),
        ("Apache Spark", "About Spark Foundry: a global media agency."),
        ("Palo Alto Networks", "This role is based in Palo Alto, CA."),
        ("Palo Alto Networks", "PAMF-Palo Alto Medical Foundation."),
        ("Statistics", "Campus Security Policy and Crime Statistics Act (Clery Act)."),
        ("Statistics", "Data from the Bureau of Labor Statistics."),
        ("Agile", "Plus, our agile, inclusive environment lets you manage your time."),
        ("Agile", "Our vision is to be an agile, innovative supply chain partner."),
        ("Git", "Obtain your Geologist in Training (GIT) certificate."),
    ],
)
def test_ordinary_word_uses_are_not_found(skill, text):
    assert not found(skill, text)


def test_one_passing_match_is_enough():
    text = "Excel in a fast-paced team. Advanced Excel skills required."
    assert found("Excel", text)


def test_alias_pattern_whole_words_only():
    pattern = alias_pattern(["SQL"])
    assert pattern.search("Strong sql skills")
    assert not pattern.search("Experience with MySQLWorkbench")


def test_alias_pattern_case_sensitive_allows_all_caps():
    pattern = alias_pattern(["React"], case_sensitive=("React",))
    assert pattern.search("REACT developer")
    assert pattern.search("React developer")
    assert not pattern.search("react developer")


def test_extract_returns_one_row_per_job_and_skill():
    jobs = pd.DataFrame(
        {
            "job_id": [1, 2, 3],
            "title": ["Data Analyst", "Barista", "Engineer"],
            "description": [
                "SQL and Python. More SQL and python.",
                "You will excel at customer service.",
                None,
            ],
        }
    )
    result = extract(jobs, build_matchers(TAXONOMY))
    assert sorted(zip(result.job_id, result.skill_name)) == [(1, "Python"), (1, "SQL")]
    assert list(result.columns) == ["job_id", "title", "skill_name", "category"]


# --- Company text ("About us") -------------------------------------------


@pytest.mark.parametrize(
    "description",
    [
        # Heading on its own line, section at the end of the posting.
        (
            "Requirements\nSQL and Excel.\n\nAbout Us\n\n"
            "Amazon Web Services pioneered cloud computing."
        ),
        # Inline heading with a colon, ended by the next job heading.
        (
            "About Us: We are a leader in machine learning.Job Description: "
            "Manage the front desk."
        ),
        # Company-name heading and "Who We Are".
        "About Acme Corp\nAcme builds data center hardware.\nDuties\nFile reports.",
        "Who We Are:\nWe offer cloud computing and project management services.",
        "Company Description\nWe provide agile water sports equipment.",
    ],
)
def test_about_company_sections_are_removed(description):
    cleaned = remove_company_text(description)
    for skill in [
        "Cloud Computing",
        "Machine Learning",
        "Data Center",
        "Project Management",
        "Agile",
    ]:
        assert not found(skill, cleaned), skill


def test_job_text_around_the_company_section_is_kept():
    description = (
        "Requirements\nAdvanced Excel skills.\n\nAbout Us\n"
        "We pioneered cloud computing.\n\nBenefits\nHealth insurance."
    )
    cleaned = remove_company_text(description)
    assert "Advanced Excel skills." in cleaned
    assert "Health insurance." in cleaned
    assert "cloud computing" not in cleaned


@pytest.mark.parametrize(
    "description",
    [
        "About the Role\nBuild machine learning models in Python.",
        "About You\nYou know machine learning and Python.",
        "About the Team\nOur team builds machine learning systems.",
        "About this job\nMachine learning engineer working in Python.",
        # No space after the heading, as scraped from LinkedIn.
        "About YouYour background includes SQL and machine learning.",
    ],
)
def test_sections_about_the_job_are_kept(description):
    assert remove_company_text(description) == description


def test_section_stops_where_the_job_starts():
    # No line break between the company blurb and the job (common on LinkedIn).
    description = (
        "Who We Are:NOVA Chemicals makes plastics. We are seeking technicians "
        "responsible for troubleshooting equipment."
    )
    cleaned = remove_company_text(description)
    assert "NOVA Chemicals makes plastics" not in cleaned
    assert found("Troubleshooting", cleaned)


def test_about_as_ordinary_word_is_not_a_heading():
    description = "About 50% travel to client sites running machine learning pilots."
    assert remove_company_text(description) == description


def test_long_section_without_a_clear_end_is_kept():
    # Unsure where the company text ends, so nothing is removed.
    description = "About Us\n" + "We build things. " * (MAX_COMPANY_SECTION // 10)
    assert company_sections(description) == []
    assert remove_company_text(description) == description


def test_profile_sentences_skip_short_and_missing_text():
    profile = "Short one. Acme is the leading provider of cloud computing services!"
    assert profile_sentences(profile) == [
        "Acme is the leading provider of cloud computing services!"
    ]
    assert profile_sentences(None) == []
    assert profile_sentences(float("nan")) == []


def test_sentences_copied_from_the_company_profile_are_removed():
    profile = (
        "Acme is the leading provider of cloud computing services.\n"
        "Visit www.acme.com to learn more."
    )
    description = (
        "Responsibilities: answer phones. Acme is the leading provider of cloud "
        "computing services. Requirements: Excel."
    )
    cleaned = remove_company_text(description, profile)
    assert not found("Cloud Computing", cleaned)
    assert found("Excel", cleaned)


def test_profile_text_is_only_removed_when_copied_word_for_word():
    profile = "Acme is the leading provider of cloud computing services."
    description = "You will design cloud computing services for Acme customers."
    assert remove_company_text(description, profile) == description


def test_extract_ignores_company_text_when_profiles_are_given():
    jobs = pd.DataFrame(
        {
            "job_id": [1, 2],
            "title": ["Receptionist", "Cloud Engineer"],
            "description": [
                "Greet visitors.\n\nAbout Us\nWe pioneered cloud computing.",
                "Design cloud computing platforms on AWS.",
            ],
            "company_description": [None, "We pioneered cloud computing."],
        }
    )
    result = extract(jobs, build_matchers(TAXONOMY))
    assert sorted(zip(result.job_id, result.skill_name)) == [
        (2, "AWS"),
        (2, "Cloud Computing"),
    ]


def test_load_jobs_attaches_company_profiles(tmp_path):
    jobs_file = tmp_path / "jobs.csv"
    companies_file = tmp_path / "companies.csv"
    pd.DataFrame(
        {
            "job_id": [1, 2],
            "company_id": [10, None],
            "title": ["A", "B"],
            "description": ["d1", "d2"],
            "location": ["NY", "SF"],
        }
    ).to_csv(jobs_file, index=False)
    pd.DataFrame(
        {"company_id": [10, 10], "name": ["Acme", "Acme"], "description": ["p", "p"]}
    ).to_csv(companies_file, index=False)

    jobs = load_jobs(jobs_file, companies_file)
    assert list(jobs.columns) == [
        "job_id",
        "company_id",
        "title",
        "description",
        "company_description",
    ]
    # A duplicated company row must not duplicate the posting.
    assert jobs["job_id"].tolist() == [1, 2]
    assert jobs["company_description"].iloc[0] == "p"
    assert pd.isna(jobs["company_description"].iloc[1])
