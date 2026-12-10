# 📊 Job Market Intelligence & Skill Gap Analyzer

An interactive data analytics project that compares Indian and global job markets, identifies in-demand technical skills, and analyzes differences in skill demand across job categories.

Built using Python, Pandas, Streamlit, and Plotly.

---

## 🎯 Project Overview

The Job Market Intelligence & Skill Gap Analyzer provides insights into employment trends and technical skill requirements using job posting datasets from India and the global market.

The project focuses on:

- Analyzing job market trends.
- Identifying in-demand technical skills.
- Comparing Indian and global skill demand.
- Classifying job roles into standardized categories.
- Identifying common and market-specific skills.
- Visualizing insights through an interactive dashboard.

---

## 📂 Datasets

The project uses two job market datasets:

### 1. Indian Job Market
- Source: Naukri.com job postings dataset.
- Dataset period: July–August 2019.
- Original records: Approximately 30,000.
- Cleaned job records: 29,418.

### 2. Global Job Market
- Source: LinkedIn job postings dataset.
- Dataset period: 2023–2024.
- Cleaned job records: 123,842.

**Note:** The datasets cover different time periods and are not a real-time representation of the current job market.

---

## ⚙️ Technologies Used

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas |
| Data Analysis | Exploratory Data Analysis |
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
| Unique Detected Skills | 57 | 67 |
| Skill Coverage | 32.35% | 36.95% |

### Important Observations

- Programming skills show relatively higher demand in the Indian dataset.
- Data Analytics has a higher share of detected skill demand in the global dataset, driven mostly by Excel.
- Database-related skills have a notable presence in the Indian dataset.
- Networking skills are detected at similar rates in both datasets (2.78% India, 2.21% global).
- Professional competencies and project management skills show considerable demand globally.
- The analysis identified 57 common detected skills and 10 additional detected skills in the global dataset.

These findings describe the available datasets, not the entire job market.

---

## 📊 Dashboard Preview

### Market Overview

![Market Overview](screenshots/dashboard_overview.png)

### Skill Analysis

![Skill Analysis](screenshots/skill_analysis.png)

---

## 🖥️ Interactive Dashboard Features

The Streamlit dashboard contains five main sections:

1. **Market Overview** – Overall comparison of Indian and global job postings.
2. **Skill Analysis** – Exploration of in-demand technical skills.
3. **Category Comparison** – India vs global demand by skill category, with the demand gap in percentage points.
4. **Market Opportunities** – Skills detected in both markets, and skills detected in only one dataset.
5. **India Job Analysis** – Top job locations and a filterable table of Indian job postings by role category.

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

### 4. Market Comparison
- Skill demand = number of postings mentioning a skill ÷ total postings in that dataset.
- Identified skills detected in both datasets and skills detected in only one.
- Compared demand across skill categories.

### Category Demand (share of all postings)

| Skill Category | India | Global |
|---|---:|---:|
| Programming | 13.73% | 5.90% |
| Databases | 8.49% | 4.51% |
| Web Development | 6.35% | 2.31% |
| Networking | 2.78% | 2.21% |
| Data Analytics | 3.70% | 16.95% |
| Professional Competencies | 5.14% | 12.15% |
| AI & Machine Learning | 0.90% | 1.97% |

---

## ⚠️ Limitations

- **Different time periods:** the Indian dataset is from 2019; the global dataset is from 2023–2024.
- **Different extraction methods:** Indian skills come from structured skill tags, while global skills come from free-text descriptions. Part of any India vs global gap may reflect this difference rather than real market differences.
- **Free-text matching is not perfect:** rules remove the most common non-skill uses of ambiguous words, but some remain, and a skill mentioned only in a company's "About us" text still counts.
- **Excel dominates Data Analytics:** Excel appears in about 16,000 global postings, mostly non-tech roles, and accounts for most of the global Data Analytics figure.
- **All postings as denominator:** most postings in both datasets are non-tech roles (about 81% in India and 93% globally fall under "Other"), so demand percentages are diluted differently in each dataset.
- **Partial coverage:** skills were detected in 32.35% of Indian and 36.95% of global postings.
- **Rule-based classification:** role categories come from keyword rules and may misclassify unusual titles.
- **Market-specific skills:** a skill detected in only one dataset is not necessarily absent from the other market.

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
├── tests/                     # Unit tests
├── reports/                   # Exported charts and tables
├── screenshots/               # Dashboard screenshots
├── docs/                      # Production-readiness checklist
├── requirements.txt           # Runtime dependencies (pinned)
└── requirements-dev.txt       # Test and lint tools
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

### 5. Run the tests (optional)

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check src/classify_job_roles.py src/extract_skills.py tests/
```

---

## 🔮 Future Improvements

- Use the same skill extraction method for both markets.
- Ignore company "About us" text when extracting skills from descriptions.
- Report skill demand among tech roles only, alongside all postings.
- Add a single command to run the full pipeline.
- Integrate more recent job market datasets.
- Add salary trend analysis.

---

**Project Type:** Data Analytics / Business Intelligence · **Domain:** Job Market Analytics and Skill Gap Analysis · **Interface:** Streamlit Interactive Dashboard