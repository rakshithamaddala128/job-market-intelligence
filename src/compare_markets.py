"""Compare skill demand between the Indian and global job markets.

Demand is measured two ways:
- among all postings in each dataset, and
- among tech postings only (see is_india_tech / is_global_tech), because most
  postings in both datasets are non-tech roles and the share differs a lot.

Ranks (1 = most demanded) are included because the two datasets detect
skills differently (structured tags vs free text), so ranks compare more
fairly than raw percentages.
"""

from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"

NON_TECH_CATEGORY = "Other"

# Naukri's own functional area for software roles, e.g.
# "IT Software - Application Programming , Maintenance".
INDIA_IT_FUNCTIONAL_AREA = r"\s*IT Software\b"


def is_india_tech(india_jobs):
    """Indian tech posting: classified as a tech role by title, or listed by
    Naukri under an "IT Software" functional area.

    The title classifier leaves uncertain titles (e.g. "Senior .Net
    Developer") in "Other", so the functional area catches those.
    """
    classified = india_jobs["role_category_standard"] != NON_TECH_CATEGORY
    it_area = (
        india_jobs["functional_area"].fillna("").str.match(INDIA_IT_FUNCTIONAL_AREA)
    )
    return classified | it_area


def is_global_tech(global_jobs):
    """Global tech posting: classified as a tech role by title."""
    return global_jobs["role_category"] != NON_TECH_CATEGORY


def demand(skills, id_col, group_col, total_jobs, prefix):
    """Postings per group (skill or category) as a count and % of total_jobs."""
    counts = (
        skills.groupby(group_col)[id_col]
        .nunique()
        .rename(f"{prefix}_job_count")
        .reset_index()
    )
    counts[f"{prefix}_demand_pct"] = (
        counts[f"{prefix}_job_count"] / total_jobs * 100
    ).round(2)
    return counts


def add_rank(table, prefix):
    """Rank by demand: 1 = most demanded; skills not detected get no rank."""
    count = table[f"{prefix}_job_count"]
    table[f"{prefix}_rank"] = (
        count.where(count > 0).rank(ascending=False, method="min").astype("Int64")
    )
    return table


def compare(
    india_skills,
    global_skills,
    group_col,
    india_total,
    global_total,
    india_tech_ids,
    global_tech_ids,
):
    """India vs global demand for each value of group_col.

    india_skills / global_skills need columns: job id, group_col.
    """
    india_tech = india_skills[india_skills["uniq_id"].isin(india_tech_ids)]
    global_tech = global_skills[global_skills["job_id"].isin(global_tech_ids)]

    parts = [
        demand(india_skills, "uniq_id", group_col, india_total, "india"),
        demand(global_skills, "job_id", group_col, global_total, "global"),
        demand(india_tech, "uniq_id", group_col, len(india_tech_ids), "india_tech"),
        demand(global_tech, "job_id", group_col, len(global_tech_ids), "global_tech"),
    ]

    table = parts[0]
    for part in parts[1:]:
        table = table.merge(part, on=group_col, how="outer")

    for prefix in ["india", "global", "india_tech", "global_tech"]:
        table[f"{prefix}_job_count"] = (
            table[f"{prefix}_job_count"].fillna(0).astype(int)
        )
        table[f"{prefix}_demand_pct"] = table[f"{prefix}_demand_pct"].fillna(0.0)
        add_rank(table, prefix)

    table["demand_gap_percentage_points"] = (
        table["india_demand_pct"] - table["global_demand_pct"]
    ).round(2)
    table["tech_demand_gap_percentage_points"] = (
        table["india_tech_demand_pct"] - table["global_tech_demand_pct"]
    ).round(2)

    return table


def market_presence(row):
    if row["india_job_count"] > 0 and row["global_job_count"] > 0:
        return "Both Markets"
    if row["india_job_count"] > 0:
        return "India Only"
    return "Global Only"


def main():
    india_skills = pd.read_csv(DATA / "india_skills_extracted.csv")
    global_skills = pd.read_csv(DATA / "global_skills_extracted.csv")
    india_jobs = pd.read_csv(DATA / "india_jobs_classified.csv")
    global_jobs = pd.read_csv(DATA / "global_jobs_classified.csv")

    india_skills["skill_name"] = india_skills["skill_name"].str.strip()
    global_skills["skill_name"] = global_skills["skill_name"].str.strip()
    global_skills = global_skills.rename(columns={"category": "skill_category"})

    india_total = india_jobs["uniq_id"].nunique()
    global_total = global_jobs["job_id"].nunique()
    india_tech_ids = set(india_jobs.loc[is_india_tech(india_jobs), "uniq_id"])
    global_tech_ids = set(global_jobs.loc[is_global_tech(global_jobs), "job_id"])

    totals = (india_total, global_total, india_tech_ids, global_tech_ids)

    # Skill comparison
    comparison = compare(india_skills, global_skills, "skill_name", *totals)
    comparison["market_presence"] = comparison.apply(market_presence, axis=1)

    skill_category = pd.concat(
        [
            india_skills[["skill_name", "skill_category"]],
            global_skills[["skill_name", "skill_category"]],
        ]
    ).drop_duplicates("skill_name")
    comparison = comparison.merge(skill_category, on="skill_name", how="left")
    comparison = comparison.sort_values("india_demand_pct", ascending=False)

    comparison.to_csv(DATA / "india_global_skill_comparison.csv", index=False)
    comparison.nlargest(20, "india_demand_pct").to_csv(
        DATA / "india_global_top_skills.csv", index=False
    )

    common = comparison[comparison["market_presence"] == "Both Markets"]
    specific = comparison[comparison["market_presence"] != "Both Markets"]
    specific = specific.sort_values("market_presence", ascending=False)
    common.to_csv(DATA / "common_skills.csv", index=False)
    specific.to_csv(DATA / "market_specific_skills.csv", index=False)

    # Category comparison
    categories = compare(india_skills, global_skills, "skill_category", *totals)
    categories.to_csv(DATA / "india_global_category_comparison.csv", index=False)

    # Headline numbers for the dashboard
    summary = pd.DataFrame(
        {
            "market": ["India", "Global"],
            "postings": [india_total, global_total],
            "tech_postings": [len(india_tech_ids), len(global_tech_ids)],
            "postings_with_skills": [
                india_skills["uniq_id"].nunique(),
                global_skills["job_id"].nunique(),
            ],
            "tech_postings_with_skills": [
                india_skills.loc[
                    india_skills["uniq_id"].isin(india_tech_ids), "uniq_id"
                ].nunique(),
                global_skills.loc[
                    global_skills["job_id"].isin(global_tech_ids), "job_id"
                ].nunique(),
            ],
        }
    )
    summary.to_csv(DATA / "market_summary.csv", index=False)

    print("\nINDIA VS GLOBAL MARKET COMPARISON")
    print("=" * 60)
    print(summary.to_string(index=False))
    print(f"\nCommon skills: {len(common)}")
    print(f"India-only skills: {(specific['market_presence'] == 'India Only').sum()}")
    print(f"Global-only skills: {(specific['market_presence'] == 'Global Only').sum()}")

    print("\nCATEGORY COMPARISON (tech postings only)")
    print(
        categories[
            [
                "skill_category",
                "india_tech_demand_pct",
                "global_tech_demand_pct",
                "india_tech_rank",
                "global_tech_rank",
            ]
        ]
        .sort_values("india_tech_rank")
        .to_string(index=False)
    )

    print("\nALL COMPARISON FILES SAVED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
