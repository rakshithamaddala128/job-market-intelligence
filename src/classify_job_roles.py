"""Classify global (LinkedIn) job titles into standard role categories.

Rules are checked in this order:
1. OVERRIDES: exact phrases for titles that a general rule would get wrong.
2. ROLE_KEYWORDS: categories in dictionary order, first match wins.

Keywords must start at a word boundary, so "it manager" matches "IT Manager"
but not "Audit Manager" or "Credit Manager". A few word endings are allowed
(see ALLOWED_SUFFIX).
"""

import re
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"
INPUT_FILE = DATA / "global_jobs_clean.csv"
OUTPUT_FILE = DATA / "global_jobs_classified.csv"

DEFAULT_CATEGORY = "Other"

# Checked before ROLE_KEYWORDS. Use for titles where a keyword from an
# earlier category would otherwise win, e.g. "data engineer" (Data Analytics)
# would capture "cybersecurity data engineer".
OVERRIDES = {
    "pl/sql developer": "Software Development",
    "pl sql developer": "Software Development",
    "product compliance qa engineer": "Other",
    "cybersecurity data engineer": "IT & Infrastructure",
    "servicenow technical business systems analyst": "IT & Infrastructure",
}

ROLE_KEYWORDS = {
    "AI & Machine Learning": [
        "machine learning",
        "ml engineer",
        "ai engineer",
        "genai engineer",
        "ai/ml",
        "artificial intelligence",
        "deep learning",
        "data scientist",
        "nlp engineer",
        "computer vision",
    ],
    "Data Analytics": [
        "data analyst",
        "business analyst",
        "business intelligence",
        "bi analyst",
        "analytics",
        "reporting analyst",
        "data engineer",
        "data architect",
        "data modeler",
        "power bi developer",
        "etl developer",
        "sql developer",
        "business systems analyst",
        "business system analyst",
        "geographic information systems analyst",
        "gis analyst",
        "principal statistical programmer",
        "snowflake developer",
        "tableau developer",
        "power bi architect",
        "sas developer",
        "big data developer",
        "big data engineer",
        "bigdata engineer",
        "nosql developer",
    ],
    "Software Development": [
        "software engineer",
        "software development engineer",
        "software developer",
        "full stack",
        "frontend developer",
        "front-end developer",
        "front end developer",
        "front end engineer",
        "front-end engineer",
        "backend",
        "back end",
        "web developer",
        "application developer",
        "java developer",
        "python developer",
        "dotnet developer",
        ".net developer",
        "salesforce developer",
        "react developer",
        "android developer",
        "ios developer",
        "ruby on rails developer",
        "java technical lead",
        "senior developer",
        "technical lead",
        "mainframe developer",
        "axiom developer",
        "drupal developer",
        "appian developer",
        "aem developer",
        "sharepoint developer",
        "angular developer",
        "php developer",
        "react native developer",
        "scala developer",
        "pega developer",
        "flutter developer",
        "golang developer",
        "software architect",
    ],
    "IT & Infrastructure": [
        "technical project manager",
        "technical program manager",
        "chief technology officer",
        "information technology manager",
        "database manager",
        "site reliability engineer",
        "cloud solutions architect",
        "cloud infrastructure engineer",
        "software support specialist",
        "mainframe engineer",
        "it support",
        "it specialist",
        "information technology support",
        "information technology technician",
        "technical support",
        "system administrator",
        "systems administrator",
        "system engineer",
        "systems engineer",
        "system analyst",
        "systems analyst",
        "network engineer",
        "network administrator",
        "network architect",
        "cloud engineer",
        "cloud architect",
        "database administrator",
        "database developer",
        "devops",
        "cybersecurity",
        "cyber security",
        "information security",
        "application security",
        "security engineer",
        "security architect",
        "security analyst",
        "servicenow developer",
        "data center technician",
        "datacenter technician",
        "it project manager",
        "it manager",
    ],
    "Quality Assurance": [
        "software quality assurance",
        "software qa",
        "qa engineer",
        "qa analyst",
        "qa tester",
        "software tester",
        "automation tester",
        "test automation",
        "performance test engineer",
        "software test engineer",
        "test engineer - software",
        "selenium tester",
        "tosca automation engineer",
    ],
}


# Word endings allowed after a keyword, so "software engineer" also matches
# "software engineering manager", "data scientist" matches "data scientists",
# "technical lead" matches "technical leader", "software architect" matches
# "software architecture". An optional plural "s" may follow ("supporters").
ALLOWED_SUFFIX = r"(?:ing|er|ure)?s?"


def keyword_pattern(keyword):
    """Compile a whole-word pattern for a lowercase keyword.

    The keyword must start at a word boundary, so "it manager" does not match
    inside "audit manager". A boundary is only required on a side that
    starts/ends with a letter or digit, so ".net developer" still matches
    inside "asp.net developer".
    """
    left = r"(?<![a-z0-9])" if keyword[0].isalnum() else ""
    right = ALLOWED_SUFFIX + r"(?![a-z0-9])" if keyword[-1].isalnum() else ""
    return re.compile(left + re.escape(keyword) + right)


_OVERRIDE_RULES = [
    (keyword_pattern(phrase), category) for phrase, category in OVERRIDES.items()
]

_CATEGORY_RULES = [
    (category, [keyword_pattern(k) for k in keywords])
    for category, keywords in ROLE_KEYWORDS.items()
]


def classify_role(title):
    """Return the standard role category for a job title."""
    if pd.isna(title):
        return DEFAULT_CATEGORY

    title = str(title).lower().strip()

    for pattern, category in _OVERRIDE_RULES:
        if pattern.search(title):
            return category

    for category, patterns in _CATEGORY_RULES:
        if any(p.search(title) for p in patterns):
            return category

    return DEFAULT_CATEGORY


def main():
    jobs = pd.read_csv(INPUT_FILE, usecols=["job_id", "title"])

    jobs["title_clean"] = jobs["title"].str.lower().str.strip()
    jobs["role_category"] = jobs["title_clean"].apply(classify_role)

    print("\nTOTAL JOB POSTINGS:", len(jobs))
    print("\nROLE CATEGORY COUNTS:")
    print(jobs["role_category"].value_counts())

    jobs.to_csv(OUTPUT_FILE, index=False)

    print("\nCLASSIFICATION COMPLETED")
    print("Saved file:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
