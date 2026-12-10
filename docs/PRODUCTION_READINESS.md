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

## Pending

- [ ] Streamlit warns that `use_container_width` (used in `app.py`) is
      deprecated; replace it with `width="stretch"` before upgrading Streamlit.
- [ ] Skill extraction counts skills mentioned only in company "About us"
      text.
- [ ] Report skill demand among tech roles, not only all postings.
- [ ] Make India and global skill extraction comparable, or keep documenting
      the difference.
- [ ] Extend Ruff and tests beyond `classify_job_roles.py` and
      `extract_skills.py`.
- [ ] Set up gitleaks (pre-commit secret scanning); not installed yet.
- [ ] CI (GitHub Actions): lint, tests, `pip-audit`, secret scan.
- [ ] Confirm the licences of the Naukri and LinkedIn source datasets allow
      redistributing the processed CSVs; add source links and attribution.
- [ ] Refresh `screenshots/` after the numbers change.

## Accepted risks

- None yet.
