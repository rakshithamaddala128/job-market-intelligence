"""Build the "What should I learn?" view: the most-requested skills per role.

For each tech role category and each market view (India, Global, Both), skills
are ordered by how often postings in that role ask for them.

Raw percentages are not comparable between the markets: global skills come
from long free-text descriptions and Indian skills from short tag lists, so
global percentages run higher across the board. Each skill's demand is
therefore scaled to the role's most-requested skill in the same market
(relative demand: 1.0 = asked as often as the top skill). The "Both" view
averages the two markets' relative demand, so each market counts equally.

Skills are then grouped into tiers by relative demand. The order is "most
requested first", not a teaching order of prerequisites.
"""

from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"

NON_TECH_CATEGORY = "Other"
VIEWS = ["Both", "India", "Global"]
TOP_N = 15

# Relative demand thresholds for the tiers.
START_HERE = 0.5
NEXT = 0.25


def role_skill_demand(skills, jobs, id_col, role_col, prefix):
    """Postings per (role, skill) as a count and % of all postings in the role.

    skills needs columns id_col, skill_name, skill_category.
    jobs needs columns id_col, role_col and decides which role a posting has.
    """
    role_sizes = jobs.groupby(role_col)[id_col].nunique().rename(f"{prefix}_postings")

    tagged = skills[[id_col, "skill_name", "skill_category"]].merge(
        jobs[[id_col, role_col]], on=id_col, how="inner"
    )
    counts = (
        tagged.groupby([role_col, "skill_name"])[id_col]
        .nunique()
        .rename(f"{prefix}_job_count")
        .reset_index()
        .rename(columns={role_col: "role_category"})
    )
    counts = counts.merge(
        role_sizes.rename_axis("role_category").reset_index(), on="role_category"
    )
    counts[f"{prefix}_demand_pct"] = (
        counts[f"{prefix}_job_count"] / counts[f"{prefix}_postings"] * 100
    ).round(2)
    return counts


def add_relative_demand(table, prefix):
    """Demand as a share of the role's most-requested skill in that market."""
    pct = table[f"{prefix}_demand_pct"]
    top = pct.groupby(table["role_category"]).transform("max")
    table[f"{prefix}_relative"] = (pct / top.where(top > 0)).fillna(0.0).round(3)
    return table


def tier(score):
    if score >= START_HERE:
        return "Start here"
    if score >= NEXT:
        return "Next"
    return "Good to have"


def learning_paths(india_demand, global_demand, skill_categories, top_n=TOP_N):
    """Top skills per role for each view, with order and tier.

    india_demand / global_demand come from role_skill_demand with prefixes
    "india" and "global". skill_categories maps skill_name to skill_category.
    """
    table = india_demand.merge(
        global_demand, on=["role_category", "skill_name"], how="outer"
    )
    for prefix in ["india", "global"]:
        table[f"{prefix}_job_count"] = table[f"{prefix}_job_count"].fillna(0)
        table[f"{prefix}_job_count"] = table[f"{prefix}_job_count"].astype(int)
        table[f"{prefix}_demand_pct"] = table[f"{prefix}_demand_pct"].fillna(0.0)
        # A skill missing in one market still belongs to a role of known size.
        table[f"{prefix}_postings"] = (
            table.groupby("role_category")[f"{prefix}_postings"]
            .transform("max")
            .fillna(0)
            .astype(int)
        )
        add_relative_demand(table, prefix)

    table = table[table["role_category"] != NON_TECH_CATEGORY]
    table = table.merge(skill_categories, on="skill_name", how="left")

    score_by_view = {
        "India": table["india_relative"],
        "Global": table["global_relative"],
        "Both": (table["india_relative"] + table["global_relative"]) / 2,
    }

    parts = []
    for view in VIEWS:
        # 4 decimals keep the Both average exact (two 3-decimal numbers), so a
        # halfway value such as 0.1475 is not rounded differently by pandas
        # and SQLite (sql/04_role_skill_order.sql).
        part = table.assign(view=view, score=score_by_view[view].round(4))
        part = part[part["score"] > 0]
        part = part.sort_values(
            ["role_category", "score", "skill_name"], ascending=[True, False, True]
        )
        part = part.groupby("role_category").head(top_n).copy()
        part["step"] = part.groupby("role_category").cumcount() + 1
        part["tier"] = part["score"].map(tier)
        parts.append(part)

    columns = [
        "role_category",
        "view",
        "step",
        "skill_name",
        "skill_category",
        "tier",
        "score",
        "india_demand_pct",
        "global_demand_pct",
        "india_job_count",
        "global_job_count",
        "india_postings",
        "global_postings",
    ]
    return pd.concat(parts, ignore_index=True)[columns]


def main():
    india_skills = pd.read_csv(DATA / "india_skills_extracted.csv")
    global_skills = pd.read_csv(DATA / "global_skills_extracted.csv")
    india_jobs = pd.read_csv(
        DATA / "india_jobs_classified.csv",
        usecols=["uniq_id", "role_category_standard"],
    )
    global_jobs = pd.read_csv(
        DATA / "global_jobs_classified.csv", usecols=["job_id", "role_category"]
    )

    india_skills["skill_name"] = india_skills["skill_name"].str.strip()
    global_skills["skill_name"] = global_skills["skill_name"].str.strip()
    global_skills = global_skills.rename(columns={"category": "skill_category"})

    # Roles come from the jobs files, so every posting counts in its role's
    # total, including postings with no detected skill.
    india_skills = india_skills.drop(columns=["role_category_standard"])
    india_demand = role_skill_demand(
        india_skills, india_jobs, "uniq_id", "role_category_standard", "india"
    )
    global_demand = role_skill_demand(
        global_skills, global_jobs, "job_id", "role_category", "global"
    )

    skill_categories = pd.concat(
        [
            india_skills[["skill_name", "skill_category"]],
            global_skills[["skill_name", "skill_category"]],
        ]
    ).drop_duplicates("skill_name")

    paths = learning_paths(india_demand, global_demand, skill_categories)
    paths.to_csv(DATA / "role_learning_paths.csv", index=False)

    print("\nWHAT TO LEARN PER ROLE (both markets, start-here skills)")
    print("=" * 60)
    both = paths[(paths["view"] == "Both") & (paths["tier"] == "Start here")]
    for role, group in both.groupby("role_category"):
        print(f"{role}: {', '.join(group['skill_name'])}")
    print("\nSaved role_learning_paths.csv")


if __name__ == "__main__":
    main()
