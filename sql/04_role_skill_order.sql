-- The "What Should I Learn?" order: top 15 skills per tech role, for the
-- India, Global and Both views, with tiers.
-- Reproduces data/processed/role_learning_paths.csv.
--
-- demand_pct = postings in the role that mention the skill / all postings
--              in the role (including postings with no detected skill).
-- relative   = demand_pct / demand_pct of the role's top skill in the same
--              market (1.0 = asked as often as the top skill). Raw
--              percentages are not compared across markets, because global
--              descriptions mention more skills than Indian tag lists.
-- Both view  = average of the two markets' relative demand; a skill not
--              detected in one market counts 0 there.
-- Rounding matches the Python pipeline at each step.

WITH jobs AS (
    SELECT 'India' AS market, uniq_id AS id, role_category_standard AS role
    FROM india_jobs
    UNION ALL
    SELECT 'Global', CAST(job_id AS TEXT), role_category
    FROM global_jobs
),

skills AS (
    SELECT 'India' AS market, uniq_id AS id, skill_name FROM india_skills
    UNION ALL
    SELECT 'Global', CAST(job_id AS TEXT), skill_name FROM global_skills
),

role_sizes AS (
    SELECT market, role, COUNT(*) AS postings
    FROM jobs
    GROUP BY market, role
),

demand AS (
    SELECT
        j.market,
        j.role,
        s.skill_name,
        ROUND(100.0 * COUNT(*) / rs.postings, 2) AS demand_pct
    FROM skills AS s
    JOIN jobs AS j
        ON j.market = s.market AND j.id = s.id
    JOIN role_sizes AS rs
        ON rs.market = j.market AND rs.role = j.role
    WHERE j.role <> 'Other'
    GROUP BY j.market, j.role, s.skill_name, rs.postings
),

relative AS (
    SELECT
        market,
        role,
        skill_name,
        ROUND(
            demand_pct / MAX(demand_pct) OVER (PARTITION BY market, role), 3
        ) AS relative
    FROM demand
),

scores AS (
    SELECT market AS view, role, skill_name, relative AS score
    FROM relative

    UNION ALL

    -- 4 decimals: the average of two 3-decimal values is exact, so halfway
    -- values are not rounded differently from the Python pipeline.
    SELECT 'Both', role, skill_name, ROUND(SUM(relative) / 2.0, 4)
    FROM relative
    GROUP BY role, skill_name
),

ordered AS (
    SELECT
        role,
        view,
        ROW_NUMBER() OVER (
            PARTITION BY role, view
            ORDER BY score DESC, skill_name
        ) AS step,
        skill_name,
        score
    FROM scores
    WHERE score > 0
),

categories AS (
    SELECT skill_name, skill_category FROM india_skills
    UNION
    SELECT skill_name, skill_category FROM global_skills
)

SELECT
    o.role AS role_category,
    o.view,
    o.step,
    o.skill_name,
    c.skill_category,
    CASE
        WHEN o.score >= 0.5 THEN 'Start here'
        WHEN o.score >= 0.25 THEN 'Next'
        ELSE 'Good to have'
    END AS tier,
    o.score
FROM ordered AS o
JOIN categories AS c USING (skill_name)
WHERE o.step <= 15
ORDER BY o.role, o.view, o.step;
