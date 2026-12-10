"""Extract skills from global (LinkedIn) job descriptions.

Each skill in the shared taxonomy is matched as a whole word in the free-text
description. Some skill names are also ordinary words ("excel at", "react
quickly", "networking events", "Palo Alto" the city), so FREE_TEXT_RULES adds
per-skill checks that only apply to free text. Indian skills come from
structured tags and do not need these rules.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"
INPUT_FILE = DATA / "global_jobs_clean.csv"
TAXONOMY_FILE = DATA / "skill_taxonomy.csv"
OUTPUT_FILE = DATA / "global_skills_extracted.csv"

# Characters on each side of a match that rules look at.
CONTEXT_CHARS = 80


@dataclass(frozen=True)
class FreeTextRule:
    """Extra checks for a skill whose name is also an ordinary word.

    case_sensitive: aliases that must match exactly as written (or in ALL
        CAPS); other aliases of the skill still ignore case.
    exclude_before: regex; the match is dropped if the text just before it
        ends with this.
    exclude_after: regex; the match is dropped if the text right after it
        starts with this.
    require_nearby: regex; the match is kept only if this appears within
        CONTEXT_CHARS characters (the match itself included).
    keep_before / keep_after: regexes; if the text just before the match ends
        with keep_before, or the text right after it starts with keep_after,
        the match is kept and the other checks are skipped.

    Context regexes ignore case. A skill counts for a job if any one of its
    matches in the description passes.
    """

    case_sensitive: tuple = ()
    exclude_before: str | None = None
    exclude_after: str | None = None
    require_nearby: str | None = None
    keep_before: str | None = None
    keep_after: str | None = None


NETWORK_TERMS = (
    r"\b(?:TCP/IP|IP|LAN|WAN|SD-WAN|VLAN|VPN|DNS|DHCP|BGP|OSPF|OSI|routers?|"
    r"routing|switch(?:es|ing)?|firewalls?|protocols?|Cisco|Juniper|Aruba|"
    r"Fortinet|wireless|Wi-?Fi|ethernet|cabling|subnet\w*|servers?|storage|"
    r"infrastructure|hardware|security|cloud|data cent(?:er|re)s?|"
    r"network (?:engineer|admin\w*|design|devices?)|TAC|REST|APIs?|HTTPS?|"
    r"request/response|latency|bandwidth|Linux|Unix|virtuali[sz]ation|VMware|"
    r"AWS|Azure|GCP|Kubernetes|containers?|equipment|telecom\w*)\b"
)

DATA_TECH_TERMS = (
    r"\b(?:Apache|Hadoop|Kafka|Databricks|PySpark|Scala|Python|SQL|Hive|Flink|"
    r"EMR|Snowflake|ETL|Airflow|Presto|Delta Lake|big data|data pipelines?|"
    r"distributed|streaming|Glue|Redshift|BigQuery|Java)\b"
)

# Rules are based on reading matched text in a 40,000-posting sample.
FREE_TEXT_RULES = {
    # Verb: "ability to excel in a fast-paced setting", "we excel at...".
    # Software: "Word and Excel in a professional capacity", "skills in excel
    # (pivot tables)", "Excel at an intermediate level".
    "Excel": FreeTextRule(
        exclude_before=(
            r"\b(?:to|will|we|you|they|who|that|can|could|must|should|would|"
            r"truly|'ll|’ll)\s+$"
        ),
        exclude_after=(
            r"\s+(?:in|at|as|within|independently|beyond)\b"
            r"(?![^.;\n]{0,30}\b(?:level|proficien|capacity))"
        ),
        keep_before=(
            r"\b(?:ms|microsoft|office|word|outlook|powerpoint|access)\W*(?:and|&)?\s*$"
        ),
        keep_after=(
            r"\s*[(/]|\s+(?:spreadsheets?|skills|formulas?|functions|files?|"
            r"workbooks?|macros|vba|pivot|templates|models?)\b"
        ),
    ),
    # "react under pressure", "React calmly in emergencies".
    "React": FreeTextRule(
        case_sensitive=("React",),
        exclude_after=(
            r"\s+(?:quickly|calmly|appropriately|professionally|promptly|"
            r"under|and respond)\b"
        ),
    ),
    # "walls, doors and windows", "windows and doors" (cleaning, construction).
    "Windows": FreeTextRule(
        case_sensitive=("Windows",),
        exclude_before=r"(?:doors|walls|glass)\W*(?:and|&)?\s*$",
        exclude_after=r"\s*(?:and|&|,)\s*doors\b",
    ),
    "LAN": FreeTextRule(case_sensitive=("LAN",)),
    # "networking events", "firm-sponsored networking", "networking skills".
    "Networking": FreeTextRule(require_nearby=NETWORK_TERMS),
    # "spark innovation", "Spark Foundry" (a media agency).
    "Apache Spark": FreeTextRule(require_nearby=DATA_TECH_TERMS),
    # "Palo Alto, CA", "Palo Alto Medical Foundation". Kept near firewall,
    # security-vendor or certification terms.
    "Palo Alto Networks": FreeTextRule(
        require_nearby=(
            r"Palo Alto Networks|firewall|NGFW|Panorama|Prisma|Cortex|XSOAR|"
            r"PCNSE|PAN-OS|security services|network security|Cisco|Juniper|"
            r"Fortinet|Check ?Point|F5|CCNA|CCNP|CCIE"
        ),
    ),
    # "Crime Statistics Act (Clery Act)", "Bureau of Labor Statistics".
    "Statistics": FreeTextRule(
        exclude_before=r"\b(?:crime|labor|labour|fire|campus|safety)\s+$",
        exclude_after=r"\s+act\b",
    ),
    # "an agile, inclusive environment" (company descriptions).
    "Agile": FreeTextRule(
        exclude_before=r"\b(?:inclusive|innovative|nimble|flexible),\s*$",
        exclude_after=(
            r"[\s,]+(?:and\s+)?(?:inclusive|innovative|nimble|flexible|"
            r"adaptable|responsive|efficient|unified)\b"
        ),
    ),
    # "Geologist in Training (GIT)".
    "Git": FreeTextRule(exclude_before=r"Training\s*\($"),
}


def alias_pattern(aliases, case_sensitive=()):
    """Build one whole-word regex for a skill's aliases.

    Aliases listed in case_sensitive match as written or in ALL CAPS; the
    rest ignore case.
    """
    parts = []
    for alias in sorted(aliases, key=len, reverse=True):
        if alias in case_sensitive:
            variants = dict.fromkeys([alias, alias.upper()])
            parts.extend(re.escape(v) for v in variants)
        else:
            parts.append("(?i:" + re.escape(alias) + ")")
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")


@dataclass(frozen=True)
class SkillMatcher:
    skill_name: str
    category: str
    pattern: re.Pattern
    # Lowercase aliases. A description that contains none of them cannot
    # match, so the slower regex is skipped (a large speed-up).
    needles: tuple = ()
    exclude_before: re.Pattern | None = None
    exclude_after: re.Pattern | None = None
    require_nearby: re.Pattern | None = None
    keep_before: re.Pattern | None = None
    keep_after: re.Pattern | None = None

    @property
    def has_context_rules(self):
        return any((self.exclude_before, self.exclude_after, self.require_nearby))

    def _match_counts(self, text, match):
        start, end = match.span()
        before = text[max(0, start - CONTEXT_CHARS) : start]
        if self.keep_before and self.keep_before.search(before):
            return True
        if self.keep_after and self.keep_after.match(text, end):
            return True
        if self.exclude_after and self.exclude_after.match(text, end):
            return False
        if self.exclude_before and self.exclude_before.search(before):
            return False
        if self.require_nearby:
            window = text[max(0, start - CONTEXT_CHARS) : end + CONTEXT_CHARS]
            if not self.require_nearby.search(window):
                return False
        return True

    def found_in(self, text, lowered=None):
        """True if the skill is mentioned in text.

        lowered: text.lower(), if the caller already has it.
        """
        lowered = text.lower() if lowered is None else lowered
        if not any(needle in lowered for needle in self.needles):
            return False
        if not self.has_context_rules:
            return self.pattern.search(text) is not None
        return any(self._match_counts(text, m) for m in self.pattern.finditer(text))


def _compile_optional(regex):
    return re.compile(regex, re.IGNORECASE) if regex else None


def build_matchers(taxonomy, rules=None):
    """Create a SkillMatcher for every row of the taxonomy."""
    rules = FREE_TEXT_RULES if rules is None else rules
    matchers = []

    for _, row in taxonomy.iterrows():
        aliases = [a.strip() for a in str(row["aliases"]).split("|") if a.strip()]
        rule = rules.get(row["skill_name"], FreeTextRule())

        matchers.append(
            SkillMatcher(
                skill_name=row["skill_name"],
                category=row["category"],
                pattern=alias_pattern(aliases, rule.case_sensitive),
                needles=tuple(a.lower() for a in aliases),
                exclude_before=_compile_optional(rule.exclude_before),
                exclude_after=_compile_optional(rule.exclude_after),
                require_nearby=_compile_optional(rule.require_nearby),
                keep_before=_compile_optional(rule.keep_before),
                keep_after=_compile_optional(rule.keep_after),
            )
        )

    return matchers


def extract(jobs, matchers):
    """Return one row per (job, skill) found in the job's description."""
    records = []

    for job_id, title, description in zip(
        jobs["job_id"], jobs["title"], jobs["description"].fillna("")
    ):
        lowered = description.lower()
        for matcher in matchers:
            if matcher.found_in(description, lowered):
                records.append(
                    {
                        "job_id": job_id,
                        "title": title,
                        "skill_name": matcher.skill_name,
                        "category": matcher.category,
                    }
                )

    columns = ["job_id", "title", "skill_name", "category"]
    return pd.DataFrame(records, columns=columns).drop_duplicates(
        subset=["job_id", "skill_name"]
    )


def main():
    jobs = pd.read_csv(INPUT_FILE, usecols=["job_id", "title", "description"])
    taxonomy = pd.read_csv(TAXONOMY_FILE)

    extracted = extract(jobs, build_matchers(taxonomy))
    extracted.to_csv(OUTPUT_FILE, index=False)

    print("\nTOTAL JOBS ANALYZED:", len(jobs))
    print("TOTAL UNIQUE JOB-SKILL MATCHES:", len(extracted))
    print("JOBS WITH DETECTED SKILLS:", extracted["job_id"].nunique())

    print("\nTOP 20 SKILLS:")
    print(extracted["skill_name"].value_counts().head(20))

    print("\nSKILLS BY CATEGORY:")
    print(extracted["category"].value_counts())

    print("\nSKILL EXTRACTION COMPLETED")


if __name__ == "__main__":
    main()
