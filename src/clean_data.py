"""Clean the raw India (Naukri) and global (LinkedIn) datasets.

Reads data/raw/, writes cleaned copies to data/processed/. Each step is a
small function so it can be tested on a tiny DataFrame.
"""

from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW = PROJECT_DIR / "data" / "raw"
PROCESSED = PROJECT_DIR / "data" / "processed"


def find_india_file(raw_dir=RAW):
    """Return the Naukri CSV in raw_dir/india, with a clear error if missing."""
    india_dir = raw_dir / "india"
    files = sorted(india_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No India CSV found in {india_dir}. Download the raw datasets "
            "first (see README, 'Run the pipeline')."
        )
    return files[0]


def clean_india_jobs(india):
    """Standardise column names, drop duplicate and incomplete postings."""
    india = india.copy()
    india.columns = india.columns.str.strip().str.lower().str.replace(" ", "_")
    india = india.drop_duplicates(subset="uniq_id")
    india = india.dropna(subset=["job_title", "location"])
    india["job_title"] = india["job_title"].str.strip()
    india["location"] = india["location"].str.strip()
    return india


def clean_global_jobs(global_jobs):
    """Standardise column names, drop duplicate and incomplete postings.

    A posting needs a description, because global skills are extracted from it.
    """
    global_jobs = global_jobs.copy()
    global_jobs.columns = global_jobs.columns.str.strip().str.lower()
    global_jobs = global_jobs.drop_duplicates(subset="job_id")
    global_jobs = global_jobs.dropna(subset=["title", "location", "description"])
    global_jobs["title"] = global_jobs["title"].str.strip()
    global_jobs["location"] = global_jobs["location"].str.strip()
    return global_jobs


def keep_cleaned_jobs(table, global_jobs):
    """Keep only the rows of table whose job_id survived cleaning."""
    return table.merge(global_jobs[["job_id"]], on="job_id", how="inner")


def clean_lookup_table(links, names, key, global_jobs):
    """Attach names to a job-to-code link table and drop removed jobs.

    Used for skills (key skill_abr) and industries (key industry_id).
    """
    named = links.merge(names, on=key, how="left")
    named = keep_cleaned_jobs(named, global_jobs)
    return named.drop_duplicates()


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    global_folder = RAW / "global"

    india = clean_india_jobs(pd.read_csv(find_india_file()))
    global_jobs = clean_global_jobs(pd.read_csv(global_folder / "postings.csv"))

    india.to_csv(PROCESSED / "india_jobs_clean.csv", index=False)
    global_jobs.to_csv(PROCESSED / "global_jobs_clean.csv", index=False)

    skills_clean = clean_lookup_table(
        pd.read_csv(global_folder / "job_skills.csv"),
        pd.read_csv(global_folder / "skills.csv"),
        "skill_abr",
        global_jobs,
    )
    skills_clean.to_csv(PROCESSED / "global_skills_clean.csv", index=False)

    salaries_clean = keep_cleaned_jobs(
        pd.read_csv(global_folder / "salaries.csv"), global_jobs
    )
    salaries_clean.to_csv(PROCESSED / "global_salaries_clean.csv", index=False)

    industries_clean = clean_lookup_table(
        pd.read_csv(global_folder / "job_industries.csv"),
        pd.read_csv(global_folder / "industries.csv"),
        "industry_id",
        global_jobs,
    )
    industries_clean.to_csv(PROCESSED / "global_industries_clean.csv", index=False)

    print("DATA CLEANING COMPLETED")

    print("\nIndia jobs:", len(india))
    print("Global jobs:", len(global_jobs))
    print("Global skill records:", len(skills_clean))
    print("Global salary records:", len(salaries_clean))
    print("Global industry records:", len(industries_clean))

    print("\nProcessed files saved in:", PROCESSED)


if __name__ == "__main__":
    main()
