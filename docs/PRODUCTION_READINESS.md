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

## Pending

- [ ] Skill extraction counts skills mentioned only in company "About us"
      text.
- [ ] Extend Ruff and tests to the remaining pipeline scripts
      (`clean_data`, `classify_india_roles`, `extract_india_skills`, etc.).
- [ ] Set up gitleaks (pre-commit secret scanning); not installed yet.
- [ ] CI (GitHub Actions): lint, tests, `pip-audit`, secret scan.
- [ ] Confirm the licences of the Naukri and LinkedIn source datasets allow
      redistributing the processed CSVs; add source links and attribution.
- [ ] Refresh `screenshots/` after the numbers change.

## Accepted risks

- India and global skills are detected differently (structured tags vs free
  text) because the Naukri dataset has no job descriptions. This cannot be
  fixed with the current data; it is mitigated by comparing ranks and
  documented in the README and the dashboard's "About the Data" tab.
