-- Tables for the processed job-posting data (SQLite).
--
-- run_sql.py creates these tables in an in-memory database and fills them
-- from the CSV files in data/processed/. The constraints check the data as
-- it loads: a duplicate posting, a skill row for an unknown posting, or a
-- missing value stops the load with an error.

CREATE TABLE india_jobs (
    uniq_id                TEXT PRIMARY KEY,
    job_title              TEXT NOT NULL,
    role_category_standard TEXT NOT NULL,  -- role from the title classifier
    functional_area        TEXT NOT NULL   -- Naukri's own job area
);

CREATE TABLE global_jobs (
    job_id        INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    role_category TEXT NOT NULL
);

-- One row per (posting, skill) detected in that posting.
CREATE TABLE india_skills (
    uniq_id        TEXT NOT NULL REFERENCES india_jobs (uniq_id),
    skill_name     TEXT NOT NULL,
    skill_category TEXT NOT NULL,
    PRIMARY KEY (uniq_id, skill_name)
);

CREATE TABLE global_skills (
    job_id         INTEGER NOT NULL REFERENCES global_jobs (job_id),
    skill_name     TEXT NOT NULL,
    skill_category TEXT NOT NULL,
    PRIMARY KEY (job_id, skill_name)
);

-- Speed up the per-skill counts. The primary keys already index the
-- posting ids, so joins on them are fast.
CREATE INDEX india_skills_by_skill ON india_skills (skill_name);
CREATE INDEX global_skills_by_skill ON global_skills (skill_name);
