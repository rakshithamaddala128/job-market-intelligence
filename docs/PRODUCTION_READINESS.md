# Production Readiness

Scope: a read-only Streamlit dashboard over static CSV files. There is no login,
database, user-submitted data, or secrets, so most auth/database guardrails do
not apply.

## Done

- `.gitignore` covers virtualenv, raw data, the large `global_jobs_clean.csv`,
  and `.streamlit/secrets.toml`.
- README is complete: setup, run, test, methodology and limitations.
- Global role classifier uses word-boundary matching (fixes "Audit Manager" /
  "Credit Manager" being labelled IT) and has unit tests (`tests/`).
- Global skill extraction has free-text rules for ambiguous skill names
  (Excel, React, Windows, LAN, Networking, Spark, Palo Alto, Statistics,
  Agile, Git), checked by sampling removed matches, with unit tests. With
  rules off, the extractor reproduces the previous output exactly.
- Runtime dependencies pinned in `requirements.txt`; unused ones (NumPy,
  scikit-learn, Seaborn) removed. Dev tools pinned in `requirements-dev.txt`.
- `run_pipeline.py` runs every step in order from the project root.
- One-off exploration scripts removed from `src/` (still in git history).
- Demand reported among tech postings as well as all postings, with
  per-market ranks; dashboard switch defaults to tech postings. Logic in
  `compare_markets.py` has unit tests.
- `use_container_width` replaced with `width="stretch"` in `app.py`.
- Dashboard has an "About the Data" tab (sources, definitions, method,
  limitations) with figures computed from the data, and a pointer to it
  under the title.
- Dashboard errors show file names only, not local paths.
- Ruff lint and formatting cover the whole repo (`pyproject.toml`); a full
  pipeline re-run after formatting produced identical outputs.
- CI (`.github/workflows/ci.yml`) on every push/PR: lint, format check,
  tests, `pip-audit`, gitleaks full-history secret scan. Actions pinned to
  commit SHAs; read-only token.
- Dependabot weekly updates for pip and GitHub Actions.
- Pre-commit hooks: detect-secrets (verified to block a fake AWS key),
  Ruff check and format. `pip-audit`: no known vulnerabilities.
- Screenshots refreshed.
- First CI run on GitHub passed all three jobs (lint and test, dependency
  audit, gitleaks full-history secret scan), 2026-12-10.
- Pay-by-skill analysis (`src/analyze_pay_by_skill.py`, pipeline step 9):
  like-for-like comparison within role and experience level, seeded
  bootstrap intervals (output is reproducible), 27 unit tests, cross-checked
  against a regression (Spearman 0.96). Dashboard "Pay by Skill" tab states
  that it shows association, not cause. NumPy now imported directly, so it is
  pinned in `requirements.txt`.
- Merged to `main` 2026-12-11 (PR #1); CI green on `main`.
- Dependabot updates applied 2026-12-11: numpy 2.5.5, pandas 3.1.2 (major),
  plotly 7.2.0, streamlit 1.68.0. Tested before applying: 133 unit tests, the
  dashboard with every widget, and a full pipeline re-run. All dashboard and
  analysis outputs were byte-identical. Only the untracked intermediate
  `global_jobs_clean.csv` changed: pandas 3 parses 596 `normalized_salary`
  values exactly as written in the source (e.g. 117332.79999999999), where
  pandas 2 rounded them. That column is not used by any analysis.
- Dataset licences checked 2026-12-14 via the Kaggle dataset metadata:
  Naukri sample (promptcloud/jobs-on-naukricom) is CC0; LinkedIn
  (arshkon/linkedin-job-postings) is CC BY-SA 4.0. Source links, licences and
  attribution added to the README and the dashboard; processed data derived
  from LinkedIn is shared under CC BY-SA 4.0.
- Deploy readiness for Streamlit Community Cloud, checked 2026-12-14 from a
  fresh clone of `main` with only `requirements.txt` installed: dashboard
  loads and every widget works on Python 3.12 (Cloud default) and 3.13; peak
  server memory 272 MB (free tier minimum about 690 MB); repo 55 MB; no
  secrets needed.
- "What Should I Learn?" tab (2026-12-15): per-role skill order built by
  pipeline step `src/build_learning_paths.py` into a small CSV, so the
  dashboard only filters precomputed rows. 21 unit tests; every role and
  market combination checked headlessly with no errors. No user input beyond
  two fixed-choice widgets.
- SQL versions of the main analyses in `sql/` (2026-12-16): SQLite from the
  standard library, no new dependency. The schema enforces primary keys,
  foreign keys and NOT NULL on load. `run_sql.py` runs only the numbered
  query files in its own folder, so a query name cannot point at another
  path. 13 tests check that the SQL results match the pipeline's CSVs.
- Deployed on Streamlit Community Cloud (2026-12-16):
  https://job-market-skills.streamlit.app/ , public, deploys from `main`
  with `app.py` as the main file and no secrets. Checked live in a headless
  browser: 8 tabs, headline numbers match local, 9 charts, no errors. Free
  tier: the app sleeps after 12 hours without visitors and wakes on the next
  visit. The Python version and main file can only be changed by deleting
  and redeploying the app.
- `main` branch protected by the GitHub ruleset "Protect main"
  (2026-12-16): changes reach `main` only through a pull request, the
  "Lint and test" and "Secret scan" CI checks must pass before merging,
  force-pushes and deleting the branch are blocked, and nobody is on the
  bypass list. Checked through the GitHub API. "Dependency audit" is not a
  required check, so a new advisory in a dependency does not block unrelated
  changes; it still runs and shows on every pull request.
- Company "About us" text ignored in global skill extraction (2026-12-16):
  sentences copied from the employer's LinkedIn profile and sections under
  an about-the-company heading are removed before matching. Conservative by
  design: a section without a clear end is kept. All 101 matches it removed
  in two samples (25,000 postings, one not used to build the rules) were
  read and were company text. Dashboard data regenerated.
  Regenerating it exposed a rounding bug: a "Both" learning-path score
  exactly halfway (0.1475) was rounded up by pandas and down by SQLite, so
  the Python and SQL orders differed. Scores are now kept to 4 decimals,
  which is exact for an average of two 3-decimal values; a test covers it.
- Every pipeline script now has unit tests (2026-12-16): `clean_data` and
  `extract_india_skills` were split into small functions without changing
  their output (all 20 committed data files identical before and after),
  and `classify_india_roles` is tested branch by branch. A missing raw data
  folder now stops `clean_data` with a clear message instead of a
  `StopIteration` error.

## Pending

- Nothing open. Ideas for later are in the README's "Future Improvements".

## Accepted risks

- India and global skills are detected differently (structured tags vs free
  text) because the Naukri dataset has no job descriptions. This cannot be
  fixed with the current data; it is mitigated by comparing ranks and
  documented in the README and the dashboard's "About the Data" tab.
- Pay by skill uses only the global data (about 70% of Naukri postings do not
  disclose salary) and only postings that state a salary (about 30% of
  global tech postings, over-representing pay-transparency states). Stated
  in the README and on the dashboard.
- Both datasets were scraped from job sites (Naukri.com, LinkedIn) by their
  publishers. The Kaggle licences cover the datasets, not the job sites' own
  terms of use. Accepted for a non-commercial portfolio project that publishes
  aggregated results and job titles, not full posting text.
- Local secret scanning uses detect-secrets instead of gitleaks, because
  this machine's Windows Application Control policy blocks the Go toolchain
  the gitleaks hook needs. `data/` is excluded locally (hex IDs cause false
  alarms). CI still runs gitleaks over everything, including `data/`.
