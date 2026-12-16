# SQL versions of the main analyses

These SQLite queries recompute the project's main numbers in SQL. Each one
gives the same result as the Python pipeline; `tests/test_sql_queries.py`
checks this on every CI run.

| Query | What it computes | Matches |
|---|---|---|
| [01_market_summary.sql](01_market_summary.sql) | Postings, tech postings and skill coverage per market | `market_summary.csv` |
| [02_skill_demand_tech.sql](02_skill_demand_tech.sql) | Skill demand % and rank among tech postings | `india_global_skill_comparison.csv` |
| [03_category_demand_tech.sql](03_category_demand_tech.sql) | Skill-category demand % and rank among tech postings | `india_global_category_comparison.csv` |
| [04_role_skill_order.sql](04_role_skill_order.sql) | "What Should I Learn?" order: top skills per role, with tiers | `role_learning_paths.csv` |

SQL used: common table expressions (`WITH`), joins, `UNION ALL`,
`GROUP BY` with `COUNT(DISTINCT ...)`, window functions (`RANK`,
`ROW_NUMBER`, `MAX ... OVER (PARTITION BY ...)`) and `CASE`.

[schema.sql](schema.sql) defines the tables with primary keys, foreign keys
and `NOT NULL`, so bad data (a duplicate posting, a skill for an unknown
posting, a missing value) stops the load with an error.

## Run

From the project root:

```bash
python sql/run_sql.py                       # list the queries
python sql/run_sql.py 02_skill_demand_tech  # run one and print the result
```

`run_sql.py` loads the CSV files from `data/processed/` into an in-memory
SQLite database (about 2 seconds). SQLite comes with Python, so nothing
extra is installed.

Pay by skill is not included: it needs `global_jobs_clean.csv`, which is too
large for the repository.
