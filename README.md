# 📊 Job Market Intelligence & Skill Gap Analyzer

[![CI](https://github.com/rakshithamaddala128/job-market-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/rakshithamaddala128/job-market-intelligence/actions/workflows/ci.yml)

**Which tech skills do employers ask for in India and globally, and which ones come with higher pay?**
This project analyses 153,000 job postings (Naukri India 2019, LinkedIn global 2023–24) with a tested Python data pipeline and an interactive Streamlit dashboard.

**▶ Live dashboard: [job-market-skills.streamlit.app](https://job-market-skills.streamlit.app/)**

## 💡 Key Findings at a Glance

1. **The core stack is the same everywhere.** SQL, Python, Java and JavaScript are among the top 8 skills in both markets.
2. **Cloud skills show the biggest gap.** AWS ranks #4 globally against #15 in India, and Azure #5 against #23.
3. **"AI pays more" is mostly about the job, not the skill.** PyTorch postings advertise 33% higher pay, but compared with similar jobs (same role and experience level) the gap shrinks to 8%, too small to be statistically clear. Apache Spark (+17%), Machine Learning (+14%) and Kubernetes (+8%) keep a clear premium.

![Pay by Skill dashboard tab](screenshots/pay_by_skill.png)

## 🛠️ What This Project Demonstrates

- **Data cleaning and joining** of two real job-posting datasets with different structures.
- **Text classification with rules:** job titles sorted into role categories, and 67 skills detected in free text, with each rule checked against real examples.
- **Fair comparison:** tech postings only, and ranks instead of raw percentages, because the two sources record skills differently.
- **Statistics:** like-for-like pay comparison with bootstrap 95% confidence intervals, cross-checked with a regression.
- **Turning analysis into a tool:** a "What Should I Learn?" view lists the most-requested skills for a chosen role and market, in order, with each skill's pay gap.
- **SQL:** the main analyses rewritten as SQLite queries (CTEs, joins, window functions), with tests that check they give the same results as the Python pipeline ([sql/](sql/)).
- **Engineering:** a reproducible one-command pipeline, 256 unit tests, and CI with linting, a dependency audit and secret scanning.

**Built with:** Python · SQL (SQLite) · pandas · NumPy · Plotly · Streamlit · pytest · Ruff · GitHub Actions

The full findings, method and limitations are below.

---

## 📂 Datasets

The project uses two job market datasets:

### 1. Indian Job Market
- Source: [Jobs On Naukri.com](https://www.kaggle.com/datasets/promptcloud/jobs-on-naukricom) by PromptCloud (Kaggle), a sample of Naukri.com job postings.
- Licence: [CC0 1.0 (public domain)](https://creativecommons.org/publicdomain/zero/1.0/).
- Dataset period: July–August 2019.
- Original records: Approximately 30,000.
- Cleaned job records: 29,418.

### 2. Global Job Market
- Source: [LinkedIn Job Postings (2023 - 2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) by Arsh Koneru (Kaggle).
- Licence: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Dataset period: 2023–2024.
- Cleaned job records: 123,842.

**Note:** The datasets cover different time periods and are not a real-time representation of the current job market.

### Data licence
The processed files in `data/processed/` are derived from the datasets above. Because the LinkedIn dataset is licensed CC BY-SA 4.0, the processed data derived from it is shared under the same [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) licence, with attribution to the original authors. The Naukri sample is public domain (CC0). Raw datasets are not included in this repository; download them from the links above.

---

## ⚙️ Technologies Used

| Category | Technologies |
|---|---|
| Programming | Python, SQL (SQLite) |
| Data Processing | Pandas, NumPy |
| Data Analysis | Exploratory data analysis, rank comparison, bootstrap confidence intervals |
| Text Processing | Rule-based role classification, taxonomy-based skill extraction (regex) |
| Visualization | Plotly, Matplotlib |
| Dashboard | Streamlit |
| Testing & Linting | pytest, Ruff |
| Development | VS Code |
| Version Control | Git, GitHub |

---

## 🔍 Project Workflow

1. Data collection from Indian and global job posting datasets.
2. Data cleaning and preprocessing.
3. Standardization of job role categories.
4. Creation of a skill taxonomy.
5. Extraction of skills from job postings.
6. Analysis of skill demand.
7. Comparison of Indian and global job markets.
8. Development of an interactive Streamlit dashboard.

---

## 📈 Key Findings

### Dataset Overview

| Metric | India | Global |
|---|---:|---:|
| Job Postings | 29,418 | 123,842 |
| Tech Postings | 11,285 (38.4%) | 8,997 (7.3%) |
| Unique Detected Skills | 57 | 67 |
| Skill Coverage (all postings) | 32.43% | 36.83% |
| Skill Coverage (tech postings) | 62.1% | 90.3% |

Findings below compare **tech postings only** and use **ranks** (1 = most demanded skill in that market). Ranks compare more fairly than percentages because global descriptions mention far more skills than Indian skill tags (see Limitations below).

### Important Observations

- **The core stack is the same in both markets.** SQL, Python, Java and JavaScript are all in the top 8 in India and globally. Skill rankings agree strongly overall (Spearman rank correlation 0.74 across the 57 skills found in both).
- **Cloud ranks much higher globally:** AWS #4 globally vs #15 in India, Azure #5 vs #23, Google Cloud #14 vs #46, Kubernetes #13 vs #54. Part of this is likely the time gap (2019 vs 2023–24), as cloud adoption grew in between.
- **The classic web stack ranks higher in India:** HTML #3 vs #17, MySQL #6 vs #35, CSS #7 vs #26.
- **Data and ML skills rank higher globally:** Data Analysis #9 vs #18, Machine Learning #10 vs #19.
- **Agile and project skills feature strongly in global descriptions** (Agile #3 globally vs #8 in India).
- 57 skills were detected in both datasets, and 10 only in the global dataset.

| Skill | India rank | Global rank |
|---|---:|---:|
| JavaScript | 1 | 8 |
| SQL | 2 | 1 |
| HTML | 3 | 17 |
| Java | 4 | 6 |
| Python | 5 | 2 |
| AWS | 15 | 4 |
| Azure | 23 | 5 |
| Machine Learning | 19 | 10 |

### Pay by Skill (global tech postings)

Based on 1,999 full-time global tech postings that state a salary in USD (median $137,177 a year). Each skill is compared **like for like**: postings with the skill against postings without it, within the same role category and experience level, with a 95% bootstrap interval.

- **Most of the "AI pays more" gap comes from the kind of job, not the skill.** Postings that mention PyTorch advertise 33% higher median pay, but compared like for like the gap falls to +8%, and the interval includes zero. TensorFlow falls from +28% to +3%, and NLP from +31% to −1%.
- **Clear like-for-like premiums:** Large Language Models +18% (only 35 postings, wide interval), Apache Spark +17%, Machine Learning +14%, Hadoop +14%, Google Cloud +11%, Kubernetes +8%, AWS +7%, Python +6%.
- **Support and office skills come with lower pay:** IT Support −41%, Technical Support −25%, Excel −16%.
- **Common skills don't set a posting apart on pay:** SQL −5%, JavaScript −6% and React −8%. These skills are asked for in many jobs, including junior ones, so on their own they don't signal higher pay.
- 11 skills show higher pay, 17 lower and 24 no clear difference.

| Skill | Postings | Raw gap | Like-for-like gap | 95% interval |
|---|---:|---:|---:|---:|
| Apache Spark | 102 | +24.4% | +17.3% | +9.9% to +24.6% |
| Machine Learning | 305 | +28.4% | +14.2% | +7.5% to +42.6% |
| Kubernetes | 162 | +14.3% | +8.2% | +2.3% to +13.3% |
| PyTorch | 53 | +33.3% | +8.4% | −0.6% to +18.5% |
| AWS | 415 | +11.3% | +6.9% | +1.9% to +9.8% |
| Python | 593 | +15.4% | +6.3% | +2.6% to +11.7% |
| SQL | 564 | −7.1% | −5.4% | −8.9% to −0.6% |
| Excel | 183 | −28.6% | −16.1% | −22.1% to −9.5% |

This shows association, not cause: a skill linked to higher pay may simply appear in harder jobs within the same broad role category.

These findings describe the available datasets, not the entire job market.

---

## 📊 Dashboard Preview

### What Should I Learn?

![What Should I Learn?](screenshots/what_to_learn.png)

### Market Overview

![Market Overview](screenshots/dashboard_overview.png)

### Skill Analysis

![Skill Analysis](screenshots/skill_analysis.png)

The Pay by Skill tab is shown at the top of this page.

---

## 🖥️ Interactive Dashboard Features

The Streamlit dashboard contains eight sections:

A sidebar switch measures demand among **tech postings** (default) or **all postings**.

1. **What Should I Learn?** – Pick a role and a market (India, Global or both) to see the most-requested skills in order, grouped into "Start here", "Next" and "Good to have", with each skill's pay gap.
2. **Market Overview** – Overall comparison of Indian and global job postings.
3. **Skill Analysis** – Top skills per market, India vs global comparison, and a table with each skill's rank in both markets.
4. **Category Comparison** – India vs global demand by skill category, with the demand gap in percentage points.
5. **Market Opportunities** – Skills detected in both markets, and skills detected in only one dataset.
6. **Pay by Skill** – Like-for-like pay gap for each skill with its 95% interval, and median pay by role and experience level (global postings).
7. **India Job Analysis** – Top job locations and a filterable table of Indian job postings by role category.
8. **About the Data** – Sources, definitions, method and limitations, with figures read from the data.

---

## 🧪 Methodology

### 1. Data Cleaning
- Removed duplicate postings (`uniq_id` for India, `job_id` for global).
- Dropped postings with a missing title or location (and, for global, a missing description).
- Standardized column names and trimmed text fields.

### 2. Job Role Classification
- Rule-based classification of job titles into: Software Development, Data Analytics, AI & Machine Learning, IT & Infrastructure, Quality Assurance, and Other.
- Keywords must start at a word boundary, so short keywords such as "it manager" do not match inside unrelated titles such as "Audit Manager" or "Credit Manager".
- Uncertain Indian classifications are flagged in a `manual_review` column (5,097 postings).

### 3. Skill Extraction
- A shared skill taxonomy of 67 skills with categories and aliases ([skill_taxonomy.csv](data/processed/skill_taxonomy.csv)).
- **India:** skills matched exactly against the structured `key_skills` field of each posting.
- **Global:** skills matched as whole words against the free-text job description.
- Some skill names are also ordinary words, so global matching has extra rules for them (see `FREE_TEXT_RULES` in [extract_skills.py](src/extract_skills.py)). For example, "excel" as a verb ("excel in a fast-paced team"), "networking events", "react under pressure", "Palo Alto, CA" and "Crime Statistics Act" are not counted. Each rule was checked by reading random samples of the matches it removed.
- Text about the employer is removed before global matching, so "we pioneered cloud computing" in an "About us" section does not count as a skill the job needs. Two checks are used: sentences copied word for word from the company's LinkedIn profile, and sections under an about-the-company heading ("About Us", "About Acme:", "Who We Are", "Company Description"). A section ends at its first line break or where the job text starts, and is left alone if no clear end is found; "About the role", "About you" and "About the team" are kept. Every one of the 101 matches this removed in two samples (25,000 postings) was company text, not a job requirement (see `remove_company_text` in [extract_skills.py](src/extract_skills.py)).

### 4. Tech Postings
- **India:** a posting is tech if its title is classified as a tech role, or Naukri lists it under an "IT Software" functional area. The functional area catches tech titles the classifier leaves in "Other" as uncertain (e.g. "Senior .Net Developer").
- **Global:** a posting is tech if its title is classified as a tech role.

### 5. Market Comparison
- Skill demand = number of postings mentioning a skill ÷ number of postings, computed for **all postings** and for **tech postings only**.
- Each skill and category is also ranked within each market (1 = most demanded).
- The dashboard has a sidebar switch between the two bases; tech postings is the default.

### 6. Pay by Skill (global only)
- **Sample:** global tech postings that are full-time and state a salary in USD. Indian postings are not used because about 70% say "Not Disclosed by Recruiter".
- **Annual pay:** the stated median, otherwise the midpoint of the advertised range, converted to a year (hourly × 2,080, weekly × 52, monthly × 12). Values outside $20,000–$1,000,000 are dropped as data-entry errors (e.g. an hourly rate marked "yearly").
- **Raw gap:** median pay of postings with a skill vs without it.
- **Like-for-like gap:** the same comparison made within each group of postings with the same role category and experience level, then combined, weighting each group by its postings with the skill. This removes the part of the gap that exists only because some roles or levels pay more in general.
- **95% interval:** bootstrap with 1,000 resamples, resampling within each group. "Higher pay" or "Lower pay" is shown only when the interval excludes zero.
- Only skills with at least 30 salaried postings are reported.
- **Cross-check:** a regression of log pay on the skill plus role-and-level groups ranks the skills almost the same way (Spearman 0.96).

### 7. What Should I Learn? (per role)
- **Demand per role:** postings in a role that mention a skill ÷ all postings in that role (including postings with no detected skill), for each market.
- **Relative demand:** each skill's demand divided by the demand for the role's most-requested skill in the same market (1.0 = asked as often as the top skill). Raw percentages are not compared across markets, because global descriptions mention more skills than Indian tag lists.
- **Order:** by relative demand in the chosen market; "Both" averages the two markets so each counts equally. The top 15 skills per role are shown.
- **Tiers:** "Start here" = relative demand of at least 0.5, "Next" = at least 0.25, otherwise "Good to have".
- The order is most requested first, not a teaching order of prerequisites. Roles with fewer than 200 postings in a market (India AI & Machine Learning, global Quality Assurance) are flagged as small samples.

### Category Demand (tech postings)

| Skill Category | India % | Global % | India rank | Global rank |
|---|---:|---:|---:|---:|
| Programming | 34.23% | 45.82% | 1 | 1 |
| Databases | 21.06% | 33.71% | 2 | 3 |
| Web Development | 15.98% | 15.85% | 3 | 8 |
| Professional Competencies | 9.62% | 31.23% | 4 | 4 |
| Data Engineering & Cloud | 5.39% | 35.99% | 6 | 2 |
| Data Analytics | 3.57% | 22.90% | 9 | 5 |
| AI & Machine Learning | 2.02% | 12.13% | 11 | 9 |

---

## ⚠️ Limitations

- **Different time periods:** the Indian dataset is from 2019; the global dataset is from 2023–2024.
- **Different extraction methods:** Indian skills come from short structured skill tags, while global skills come from long free-text descriptions that mention many more skills. Among tech postings, 90% of global but 62% of Indian postings have at least one detected skill, so global percentages run higher across the board. Compare ranks rather than raw percentages.
- **Free-text matching is not perfect:** rules remove the most common non-skill uses of ambiguous words and most company "About us" text, but some remain. Company text with no recognisable heading (for example a blurb at the start of a posting with no "About us" title) still counts.
- **Different tech definitions:** Indian tech postings use Naukri's functional area as well as job titles; LinkedIn has no equivalent field, so global tech postings rely on titles alone and likely miss some tech roles with generic titles.
- **All postings view:** most postings are non-tech (about 62% in India and 93% globally), so the "all postings" percentages are diluted differently in each dataset and mostly reflect non-tech roles (for example, Excel in office jobs).
- **Limited skill list:** 67 skills. Some common ones, such as Angular, are not included.
- **Rule-based classification:** role categories come from keyword rules and may misclassify unusual titles.
- **Market-specific skills:** a skill detected in only one dataset is not necessarily absent from the other market.
- **Pay by skill is association, not cause,** and covers only the global data. Role categories are broad, so a skill can stand for a better- or worse-paid kind of job within the same category (for example IT Support within IT & Infrastructure). Salaries are advertised ranges, not actual pay. Only about 30% of global tech postings state a salary, and those come about twice as often from states with pay-transparency laws (39% from California, New York, Washington or Colorado, against 20% of postings without a salary), where pay tends to be higher.

Results are dataset-based observations, not a direct measurement of current job-market demand.

---

## 🗂️ Project Structure

```text
job-market-intelligence/
├── app.py                     # Streamlit dashboard
├── run_pipeline.py            # Runs every pipeline step in order
├── data/
│   ├── raw/                   # Source datasets (not committed, see below)
│   │   ├── india/
│   │   └── global/
│   └── processed/             # Cleaned, classified and comparison CSVs used by the dashboard
├── src/                       # Data pipeline scripts
├── sql/                       # SQLite versions of the main analyses
├── tests/                     # Unit tests
├── reports/                   # Exported charts and tables
├── screenshots/               # Dashboard screenshots
├── docs/                      # Production-readiness checklist
├── requirements.txt           # Runtime dependencies (pinned)
├── requirements-dev.txt       # Test, lint, audit and pre-commit tools
├── pyproject.toml             # Ruff and pytest settings
├── .pre-commit-config.yaml    # Checks run before each commit
└── .github/                   # CI workflow and Dependabot config
```

### Pipeline

Run every step in order with:

```bash
python run_pipeline.py
```

| Step | Script | Output |
|---|---|---|
| 1 | `src/clean_data.py` | `india_jobs_clean.csv`, `global_jobs_clean.csv`, global skills/salaries/industries |
| 2 | `src/create_skill_taxonomy.py` | `skill_taxonomy.csv` |
| 3 | `src/classify_india_roles.py` | `india_jobs_classified.csv` |
| 4 | `src/classify_job_roles.py` | `global_jobs_classified.csv` |
| 5 | `src/extract_india_skills.py` | `india_skills_extracted.csv`, India demand tables |
| 6 | `src/extract_skills.py` | `global_skills_extracted.csv` |
| 7 | `src/compare_markets.py` | comparison, common and market-specific skill tables |
| 8 | `src/analyze_global_skills.py` | `reports/global_top_20_skills.csv` and `.png` (from LinkedIn's own skill tags) |
| 9 | `src/analyze_pay_by_skill.py` | `global_pay_by_skill.csv`, `global_pay_by_role_level.csv` |
| 10 | `src/build_learning_paths.py` | `role_learning_paths.csv` (most-requested skills per role) |

Re-running the pipeline needs the raw datasets in `data/raw/`. The dashboard itself only needs the files already in `data/processed/`.

---

## 🚀 How to Run the Project

### 1. Clone the repository

```bash
git clone https://github.com/rakshithamaddala128/job-market-intelligence.git
cd job-market-intelligence
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the dashboard

```bash
python -m streamlit run app.py
```

Open the local URL shown in the terminal, usually `http://localhost:8501`.

### 5. Development setup (optional)

```bash
python -m pip install -r requirements-dev.txt
python -m pre_commit install      # run secret scan, lint and format checks before each commit

python -m pytest                  # tests
python -m ruff check .            # lint
python -m ruff format --check .   # formatting
python -m pip_audit -r requirements.txt -r requirements-dev.txt   # known vulnerabilities
```

### 6. Run the SQL queries (optional)

```bash
python sql/run_sql.py                       # list the queries
python sql/run_sql.py 02_skill_demand_tech  # run one and print the result
```

The queries recompute the main results in SQLite from `data/processed/`. See [sql/README.md](sql/README.md).

**Continuous integration:** every push and pull request runs the tests, lint,
formatting check, a dependency vulnerability audit and a
[gitleaks](https://github.com/gitleaks/gitleaks) secret scan of the full git
history ([ci.yml](.github/workflows/ci.yml)). Dependabot proposes weekly
updates for Python packages and GitHub Actions.

---

## 🔮 Future Improvements

- Use the same skill extraction method for both markets.
- Expand the skill list (for example Angular) and resolve the India classifier's uncertain titles.
- Integrate more recent job market datasets, so both markets cover the same period.
- Compare pay within narrower roles (e.g. "data engineer" rather than "Data Analytics") and by US state.

---

**Project Type:** Data Analytics / Business Intelligence · **Domain:** Job Market Analytics and Skill Gap Analysis · **Interface:** Streamlit Interactive Dashboard