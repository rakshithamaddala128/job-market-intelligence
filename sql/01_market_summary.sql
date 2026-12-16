-- Headline numbers per market: postings, tech postings, and how many of
-- each have at least one detected skill.
-- Reproduces data/processed/market_summary.csv.
--
-- Tech posting:
--   India  = a tech role from the title classifier, or Naukri lists the
--            posting under an "IT Software" functional area.
--   Global = a tech role from the title classifier.
-- GLOB is used rather than LIKE because LIKE ignores case in SQLite.

WITH jobs AS (
    SELECT
        'India' AS market,
        uniq_id AS id,
        (role_category_standard <> 'Other'
         OR LTRIM(functional_area) GLOB 'IT Software*') AS is_tech
    FROM india_jobs

    UNION ALL

    SELECT 'Global', CAST(job_id AS TEXT), role_category <> 'Other'
    FROM global_jobs
),

tagged AS (
    SELECT DISTINCT 'India' AS market, uniq_id AS id FROM india_skills
    UNION ALL
    SELECT DISTINCT 'Global', CAST(job_id AS TEXT) FROM global_skills
)

SELECT
    j.market,
    COUNT(*) AS postings,
    SUM(j.is_tech) AS tech_postings,
    COUNT(t.id) AS postings_with_skills,
    SUM(j.is_tech AND t.id IS NOT NULL) AS tech_postings_with_skills
FROM jobs AS j
LEFT JOIN tagged AS t
    ON t.market = j.market AND t.id = j.id
GROUP BY j.market
ORDER BY j.market = 'Global';  -- India first
