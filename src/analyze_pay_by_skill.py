"""Estimate how advertised pay differs between global tech postings that ask
for a skill and those that don't.

Sample: global (LinkedIn) tech postings that state a salary in USD, are
full-time, and whose annual pay is between MIN_PAY and MAX_PAY.

For each skill mentioned by at least MIN_POSTINGS of those postings, two
numbers are reported:

- raw premium: median pay of postings with the skill vs without it.
- like-for-like premium: the same comparison made separately within each
  group of postings with the same role category and experience level, then
  combined. This removes the part of the gap that only exists because, for
  example, Machine Learning roles or senior roles pay more in general.

A 95% bootstrap interval is given for the like-for-like premium. Neither
number shows that learning a skill causes higher pay.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from compare_markets import is_global_tech

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data" / "processed"

# Pay periods converted to a year, assuming 40 hours x 52 weeks.
PERIODS_PER_YEAR = {
    "YEARLY": 1,
    "MONTHLY": 12,
    "BIWEEKLY": 26,
    "WEEKLY": 52,
    "HOURLY": 2080,
}

# Outside this range the salary is almost always a data-entry error, such as
# an hourly rate marked as yearly ("$30 per year").
MIN_PAY = 20_000
MAX_PAY = 1_000_000

MIN_POSTINGS = 30  # salaried postings needed before a skill is reported
MIN_COMPARISON_GROUP = 5  # postings without the skill needed in a group
BOOTSTRAP_SAMPLES = 1000
SEED = 42

# LinkedIn experience levels merged where they are too small on their own.
LEVELS = {
    "Internship": "Entry level",
    "Entry level": "Entry level",
    "Associate": "Associate",
    "Mid-Senior level": "Mid-Senior level",
    "Director": "Director",
    "Executive": "Director",
}
LEVEL_NOT_STATED = "Not stated"


def annual_pay(jobs):
    """Annual pay: the stated median, else the midpoint of min and max."""
    pay = jobs["med_salary"].fillna((jobs["min_salary"] + jobs["max_salary"]) / 2)
    return pay * jobs["pay_period"].map(PERIODS_PER_YEAR)


def experience_level(jobs):
    return jobs["formatted_experience_level"].map(LEVELS).fillna(LEVEL_NOT_STATED)


def salary_sample(jobs):
    """Postings usable for pay comparison, with annual_pay and level columns.

    jobs needs the salary columns, currency, formatted_work_type,
    formatted_experience_level and role_category.
    """
    jobs = jobs.assign(annual_pay=annual_pay(jobs), level=experience_level(jobs))
    usable = (
        is_global_tech(jobs)
        & (jobs["currency"] == "USD")
        & (jobs["formatted_work_type"] == "Full-time")
        & jobs["annual_pay"].between(MIN_PAY, MAX_PAY)
    )
    return jobs.loc[usable, ["job_id", "role_category", "level", "annual_pay"]]


def comparison_groups(sample, has_skill):
    """(with-skill pay, without-skill pay) arrays for each role and level group
    that can be compared: at least one posting with the skill and
    MIN_COMPARISON_GROUP without it."""
    groups = []
    for _, group in sample.groupby(["role_category", "level"]):
        flag = has_skill.loc[group.index]
        with_skill = group.loc[flag, "annual_pay"].to_numpy()
        without = group.loc[~flag, "annual_pay"].to_numpy()
        if len(with_skill) > 0 and len(without) >= MIN_COMPARISON_GROUP:
            groups.append((with_skill, without))
    return groups


def like_for_like_premium(groups):
    """Combined pay premium across groups, as a fraction (0.1 = 10% more).

    Within each group: log(median with / median without). Groups are
    weighted by how many postings with the skill they hold.
    """
    weights = np.array([len(w) for w, _ in groups])
    log_ratios = np.array([np.log(np.median(w) / np.median(wo)) for w, wo in groups])
    return float(np.exp(np.average(log_ratios, weights=weights)) - 1)


def bootstrap_interval(groups, rng, samples=BOOTSTRAP_SAMPLES):
    """95% interval for like_for_like_premium, resampling postings within each
    group so the group sizes stay fixed."""
    weights = np.array([len(w) for w, _ in groups])
    log_ratios = np.empty((samples, len(groups)))
    for i, (with_skill, without) in enumerate(groups):
        w = rng.choice(with_skill, size=(samples, len(with_skill)))
        wo = rng.choice(without, size=(samples, len(without)))
        log_ratios[:, i] = np.log(np.median(w, axis=1) / np.median(wo, axis=1))
    premiums = np.exp(log_ratios @ weights / weights.sum()) - 1
    low, high = np.percentile(premiums, [2.5, 97.5])
    return float(low), float(high)


def verdict(low, high):
    if low > 0:
        return "Higher pay"
    if high < 0:
        return "Lower pay"
    return "No clear difference"


def pay_by_skill(sample, skills, min_postings=MIN_POSTINGS, seed=SEED):
    """One row per skill with enough salaried postings.

    skills needs columns job_id and skill_name (one row per job and skill).
    """
    sample = sample.reset_index(drop=True)
    rng = np.random.default_rng(seed)
    skills = skills[skills["job_id"].isin(sample["job_id"])]
    jobs_by_skill = skills.groupby("skill_name")["job_id"].apply(set)

    rows = []
    for skill in sorted(jobs_by_skill.index):
        has_skill = sample["job_id"].isin(jobs_by_skill[skill])
        postings = int(has_skill.sum())
        if postings < min_postings:
            continue

        groups = comparison_groups(sample, has_skill)
        premium = like_for_like_premium(groups)
        low, high = bootstrap_interval(groups, rng)
        median_with = sample.loc[has_skill, "annual_pay"].median()
        median_without = sample.loc[~has_skill, "annual_pay"].median()

        rows.append(
            {
                "skill_name": skill,
                "postings_with_salary": postings,
                "postings_compared": sum(len(w) for w, _ in groups),
                "median_pay_with_skill": round(median_with),
                "median_pay_without_skill": round(median_without),
                "raw_premium_pct": round((median_with / median_without - 1) * 100, 1),
                "like_for_like_premium_pct": round(premium * 100, 1),
                "interval_low_pct": round(low * 100, 1),
                "interval_high_pct": round(high * 100, 1),
                "verdict": verdict(low, high),
            }
        )

    table = pd.DataFrame(rows)
    return table.sort_values(
        "like_for_like_premium_pct", ascending=False, ignore_index=True
    )


def pay_by_role_and_level(sample, min_postings=10):
    """Median annual pay for each role category and experience level."""
    table = (
        sample.groupby(["role_category", "level"])["annual_pay"]
        .agg(postings="size", median_pay="median")
        .reset_index()
    )
    table["median_pay"] = table["median_pay"].round().astype(int)
    return table[table["postings"] >= min_postings].reset_index(drop=True)


def main():
    columns = [
        "job_id",
        "min_salary",
        "med_salary",
        "max_salary",
        "pay_period",
        "currency",
        "formatted_work_type",
        "formatted_experience_level",
    ]
    jobs = pd.read_csv(DATA / "global_jobs_clean.csv", usecols=columns)
    roles = pd.read_csv(
        DATA / "global_jobs_classified.csv", usecols=["job_id", "role_category"]
    )
    skills = pd.read_csv(
        DATA / "global_skills_extracted.csv", usecols=["job_id", "skill_name"]
    ).drop_duplicates()

    sample = salary_sample(jobs.merge(roles, on="job_id"))
    by_skill = pay_by_skill(sample, skills)
    by_level = pay_by_role_and_level(sample)

    by_skill.to_csv(DATA / "global_pay_by_skill.csv", index=False)
    by_level.to_csv(DATA / "global_pay_by_role_level.csv", index=False)

    print("\nPAY BY SKILL (global tech postings, full-time, USD)")
    print("=" * 60)
    print(f"Postings with usable salary: {len(sample):,}")
    print(f"Median annual pay: ${sample['annual_pay'].median():,.0f}")
    print(f"Skills reported (>= {MIN_POSTINGS} postings): {len(by_skill)}")
    print(
        by_skill[
            [
                "skill_name",
                "postings_with_salary",
                "raw_premium_pct",
                "like_for_like_premium_pct",
                "verdict",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
