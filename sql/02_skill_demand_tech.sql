-- Skill demand among tech postings, per market, with each skill's rank.
-- Reproduces the india_tech_* and global_tech_* columns of
-- data/processed/india_global_skill_comparison.csv.
--
-- demand_pct = tech postings that mention the skill / all tech postings.
-- rank       = 1 for the most-demanded skill in that market; ties share
--              the best rank (RANK, not DENSE_RANK).

WITH tech_jobs AS (
    SELECT 'India' AS market, uniq_id AS id
    FROM india_jobs
    WHERE role_category_standard <> 'Other'
       OR LTRIM(functional_area) GLOB 'IT Software*'

    UNION ALL

    SELECT 'Global', CAST(job_id AS TEXT)
    FROM global_jobs
    WHERE role_category <> 'Other'
),

skills AS (
    SELECT 'India' AS market, uniq_id AS id, skill_name, skill_category
    FROM india_skills
    UNION ALL
    SELECT 'Global', CAST(job_id AS TEXT), skill_name, skill_category
    FROM global_skills
),

tech_totals AS (
    SELECT market, COUNT(*) AS tech_postings
    FROM tech_jobs
    GROUP BY market
),

counts AS (
    SELECT s.market, s.skill_name, s.skill_category, COUNT(*) AS job_count
    FROM skills AS s
    JOIN tech_jobs AS t
        ON t.market = s.market AND t.id = s.id
    GROUP BY s.market, s.skill_name, s.skill_category
)

SELECT
    c.market,
    c.skill_name,
    c.skill_category,
    c.job_count,
    ROUND(100.0 * c.job_count / tt.tech_postings, 2) AS demand_pct,
    RANK() OVER (PARTITION BY c.market ORDER BY c.job_count DESC) AS rank
FROM counts AS c
JOIN tech_totals AS tt USING (market)
ORDER BY c.market = 'Global', rank, c.skill_name;
