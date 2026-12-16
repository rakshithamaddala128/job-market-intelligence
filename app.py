from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Job Market Intelligence", page_icon="📊", layout="wide")

DATA = Path(__file__).resolve().parent / "data" / "processed"

st.title("📊 Job Market Intelligence & Skill Gap Analyzer")
st.markdown("### Comparative Analysis of Indian and Global IT Job Markets")
st.caption(
    "The two datasets differ in year, source and how skills were detected. "
    "Read the **About the Data** tab before drawing conclusions."
)


# LOAD DATA
@st.cache_data
def load_data():
    filenames = {
        "india_jobs": "india_jobs_classified.csv",
        "global_jobs": "global_jobs_classified.csv",
        "summary": "market_summary.csv",
        "comparison": "india_global_skill_comparison.csv",
        "categories": "india_global_category_comparison.csv",
        "common": "common_skills.csv",
        "specific": "market_specific_skills.csv",
        "pay_by_skill": "global_pay_by_skill.csv",
        "pay_by_level": "global_pay_by_role_level.csv",
        "learning_paths": "role_learning_paths.csv",
    }

    result = {}
    for key, filename in filenames.items():
        path = DATA / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path.name}")
        result[key] = pd.read_csv(path)
    return result


try:
    data = load_data()
except FileNotFoundError as error:
    st.error(f"Data loading error: {error}. Run `python run_pipeline.py` first.")
    st.stop()

india_jobs = data["india_jobs"]
global_jobs = data["global_jobs"]
summary = data["summary"].set_index("market")
comparison = data["comparison"]
categories = data["categories"]
common = data["common"]
specific = data["specific"]
pay_by_skill = data["pay_by_skill"]
pay_by_level = data["pay_by_level"]
learning_paths = data["learning_paths"]


# SIDEBAR
st.sidebar.title("Settings")

basis = st.sidebar.radio(
    "Measure demand among",
    ["Tech roles only", "All postings"],
    help=(
        "Most postings in both datasets are non-tech roles, and the share "
        "differs a lot between them. 'Tech roles only' compares like with like."
    ),
)
TECH = basis == "Tech roles only"

# Column names for the selected basis
PREFIX = {
    "India": "india_tech" if TECH else "india",
    "Global": "global_tech" if TECH else "global",
}
PCT = {m: f"{p}_demand_pct" for m, p in PREFIX.items()}
RANK = {m: f"{p}_rank" for m, p in PREFIX.items()}
GAP = "tech_demand_gap_percentage_points" if TECH else "demand_gap_percentage_points"
BASIS_LABEL = "% of tech postings" if TECH else "% of all postings"

st.sidebar.markdown("---")
st.sidebar.write("**India dataset:** Naukri, 2019")
st.sidebar.write("**Global dataset:** LinkedIn, 2023–2024")
st.sidebar.caption(
    "Tech roles: India = tech job title or Naukri 'IT Software' functional "
    "area; Global = tech job title."
)


# OVERVIEW METRICS
st.header("Market Overview")

c1, c2, c3, c4 = st.columns(4)
for col, market in [(c1, "India"), (c2, "Global")]:
    row = summary.loc[market]
    col.metric(
        f"{market} Job Postings",
        f"{row['postings']:,}",
        f"{row['tech_postings']:,} tech ({row['tech_postings'] / row['postings']:.1%})",
        delta_color="off",
    )
for col, market in [(c3, "India"), (c4, "Global")]:
    row = summary.loc[market]
    if TECH:
        coverage = row["tech_postings_with_skills"] / row["tech_postings"]
    else:
        coverage = row["postings_with_skills"] / row["postings"]
    col.metric(
        f"{market} Skill Coverage",
        f"{coverage:.1%}",
        help="Postings with at least one detected skill",
    )

st.markdown("---")


def with_market_labels(table, id_col):
    """Long format with a readable Market column, for grouped bar charts."""
    long = table.melt(
        id_vars=id_col,
        value_vars=[PCT["India"], PCT["Global"]],
        var_name="Market",
        value_name="Demand (%)",
    )
    long["Market"] = long["Market"].map(
        {PCT["India"]: "India", PCT["Global"]: "Global"}
    )
    return long


tab_learn, tab1, tab2, tab3, tab4, tab_pay, tab5, tab6 = st.tabs(
    [
        "What Should I Learn?",
        "Market Overview",
        "Skill Analysis",
        "Category Comparison",
        "Market Opportunities",
        "Pay by Skill",
        "India Job Analysis",
        "About the Data",
    ]
)


# TAB: WHAT SHOULD I LEARN?
# Same colors Plotly gives India and Global in the other tabs' charts.
MARKET_COLORS = {"India": "#636EFA", "Global": "#EF553B"}
TIERS = ["Start here", "Next", "Good to have"]
SMALL_SAMPLE = 200

with tab_learn:
    st.subheader("What Should I Learn?")
    st.caption(
        "Pick a role to see the skills its job postings ask for most, in order. "
        "Built from the postings in that role only. The sidebar setting does "
        "not apply here."
    )

    left, right = st.columns([2, 3])
    learn_roles = sorted(learning_paths["role_category"].unique())
    # Open on a role with a large sample in both markets.
    default_role = "Data Analytics"
    learn_role = left.selectbox(
        "Role you want",
        learn_roles,
        index=learn_roles.index(default_role) if default_role in learn_roles else 0,
    )
    learn_view = right.radio(
        "Where do you want to work?",
        ["Both", "India", "Global"],
        horizontal=True,
        help="'Both' gives the two markets equal weight.",
    )

    path = learning_paths[
        (learning_paths["role_category"] == learn_role)
        & (learning_paths["view"] == learn_view)
    ].sort_values("step")
    role_size = {
        "India": int(path["india_postings"].iloc[0]),
        "Global": int(path["global_postings"].iloc[0]),
    }
    shown_markets = ["India", "Global"] if learn_view == "Both" else [learn_view]

    c1, c2 = st.columns(2)
    c1.metric(f"India {learn_role} postings", f"{role_size['India']:,}")
    c2.metric(f"Global {learn_role} postings", f"{role_size['Global']:,}")
    small = [m for m in shown_markets if role_size[m] < SMALL_SAMPLE]
    if small:
        st.warning(
            f"Small sample: fewer than {SMALL_SAMPLE} {learn_role} postings in "
            f"{' and '.join(small)}. Treat the order as a rough guide."
        )

    columns = st.columns(len(TIERS))
    for col, tier_name in zip(columns, TIERS):
        col.markdown(f"**{tier_name}**")
        skills = path[path["tier"] == tier_name]
        if skills.empty:
            col.caption("None")
        for step, skill in zip(skills["step"], skills["skill_name"]):
            col.markdown(f"{step}. {skill}")
    st.caption(
        "**Start here** = asked for at least half as often as the role's top "
        "skill. **Next** = at least a quarter as often. The order is most "
        "requested first, not a teaching order: learn basics such as "
        "programming before frameworks that build on them."
    )

    chart = path.melt(
        id_vars=["step", "skill_name"],
        value_vars=["india_demand_pct", "global_demand_pct"],
        var_name="Market",
        value_name="Demand (%)",
    )
    chart["Market"] = chart["Market"].map(
        {"india_demand_pct": "India", "global_demand_pct": "Global"}
    )
    fig = px.bar(
        chart,
        x="Demand (%)",
        y="skill_name",
        color="Market",
        color_discrete_map=MARKET_COLORS,
        barmode="group",
        orientation="h",
        title=f"How often {learn_role} postings ask for each skill",
        labels={"skill_name": "Skill", "Demand (%)": f"% of {learn_role} postings"},
        category_orders={
            "skill_name": path["skill_name"].tolist(),
            # Horizontal bars stack upward: drawing Global first puts India
            # on top in each pair; the legend is reversed to match.
            "Market": ["Global", "India"],
        },
    )
    fig.update_layout(
        height=28 * len(path) + 180,
        bargap=0.3,
        bargroupgap=0.1,
        barcornerradius=4,
        xaxis={"ticksuffix": "%"},
        legend={
            "orientation": "h",
            "y": 1.02,
            "yanchor": "bottom",
            "x": 0,
            "title": None,
            "traceorder": "reversed",
        },
        margin={"t": 100},
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Global percentages run higher across the board, because long global "
        "descriptions mention more skills than short Indian tag lists. That is "
        "why the order compares each skill with the top skill in its own market "
        "rather than comparing raw percentages."
    )

    pay = pay_by_skill.set_index("skill_name")
    table = path.assign(
        pay_gap=path["skill_name"].map(pay["like_for_like_premium_pct"]),
        pay_verdict=path["skill_name"].map(pay["verdict"]).fillna("Not measured"),
    )
    st.dataframe(
        table[
            [
                "step",
                "skill_name",
                "skill_category",
                "tier",
                "india_demand_pct",
                "global_demand_pct",
                "pay_gap",
                "pay_verdict",
            ]
        ],
        column_config={
            "step": "Step",
            "skill_name": "Skill",
            "skill_category": "Category",
            "tier": "Tier",
            "india_demand_pct": st.column_config.NumberColumn(
                "India %", format="%.1f%%"
            ),
            "global_demand_pct": st.column_config.NumberColumn(
                "Global %", format="%.1f%%"
            ),
            "pay_gap": st.column_config.NumberColumn(
                "Pay Gap (Global)", format="%+.1f%%"
            ),
            "pay_verdict": "Pay Verdict",
        },
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "Pay gap: like-for-like difference in advertised pay for global tech "
        "postings with the skill (see the Pay by Skill tab). It shows "
        "association, not cause. 'Not measured' means too few postings with a "
        "stated salary."
    )


# TAB 1: MARKET OVERVIEW
with tab1:
    st.subheader("Job Role Distribution")

    india_roles = (
        india_jobs["role_category_standard"]
        .value_counts()
        .rename_axis("Role")
        .reset_index(name="Job Count")
    )
    india_roles["Market"] = "India"
    global_roles = (
        global_jobs["role_category"]
        .value_counts()
        .rename_axis("Role")
        .reset_index(name="Job Count")
    )
    global_roles["Market"] = "Global"

    roles = pd.concat([india_roles, global_roles], ignore_index=True)
    is_other = roles["Role"] == "Other"
    other_count = roles[is_other].set_index("Market")["Job Count"]

    # "Other" is far larger than every tech category, so it would flatten
    # the chart; its counts are shown in the caption instead.
    fig = px.bar(
        roles[~is_other],
        x="Role",
        y="Job Count",
        color="Market",
        barmode="group",
        title="Tech Job Titles by Role Category",
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Not shown: titles classified as 'Other' (non-tech or unclear): "
        f"India {other_count.get('India', 0):,}, "
        f"Global {other_count.get('Global', 0):,}. "
        "Some Indian 'Other' postings still count as tech through Naukri's "
        "'IT Software' functional area."
    )

    st.subheader("Skill Extraction Coverage")

    total_col = "tech_postings" if TECH else "postings"
    with_col = "tech_postings_with_skills" if TECH else "postings_with_skills"
    coverage = pd.DataFrame(
        {
            "Market": ["India", "Global"],
            "Jobs With Detected Skills": [
                summary.loc[m, with_col] for m in ["India", "Global"]
            ],
            "Jobs Without Detected Skills": [
                summary.loc[m, total_col] - summary.loc[m, with_col]
                for m in ["India", "Global"]
            ],
        }
    )
    fig = px.bar(
        coverage.melt(id_vars="Market", var_name="Skill Detection", value_name="Jobs"),
        x="Market",
        y="Jobs",
        color="Skill Detection",
        barmode="stack",
        title=f"Skill Extraction Coverage ({basis.lower()})",
    )
    st.plotly_chart(fig, width="stretch")


# TAB 2: SKILL ANALYSIS
with tab2:
    st.subheader("Top Skills")

    market = st.selectbox("Select Market", ["India", "Global"])
    top_n = st.slider("Number of Skills", 5, 30, 15)

    top_skills = comparison.nlargest(top_n, PCT[market])
    fig = px.bar(
        top_skills.sort_values(PCT[market]),
        x=PCT[market],
        y="skill_name",
        orientation="h",
        title=f"Top {top_n} Skills in {market} ({BASIS_LABEL})",
        labels={PCT[market]: f"Demand ({BASIS_LABEL})", "skill_name": "Skill"},
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("India vs Global Skill Demand")
    fig = px.bar(
        with_market_labels(comparison.nlargest(15, PCT["India"]), "skill_name"),
        x="skill_name",
        y="Demand (%)",
        color="Market",
        barmode="group",
        title=f"Top 15 Indian Skills Compared ({BASIS_LABEL})",
        labels={"skill_name": "Skill"},
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Detailed Skill Comparison")
    st.caption(
        "Rank 1 = most demanded skill in that market. Ranks compare more fairly "
        "than percentages, because India skills come from structured tags and "
        "global skills from free-text descriptions."
    )
    st.dataframe(
        comparison[
            [
                "skill_name",
                RANK["India"],
                RANK["Global"],
                PCT["India"],
                PCT["Global"],
                GAP,
                "market_presence",
            ]
        ]
        .sort_values(PCT["India"], ascending=False)
        .rename(
            columns={
                "skill_name": "Skill",
                RANK["India"]: "India Rank",
                RANK["Global"]: "Global Rank",
                PCT["India"]: "India %",
                PCT["Global"]: "Global %",
                GAP: "Gap (pp)",
                "market_presence": "Detected In",
            }
        ),
        width="stretch",
        hide_index=True,
    )


# TAB 3: CATEGORY COMPARISON
with tab3:
    st.subheader("Demand by Skill Category")

    view = st.radio(
        "Select View", ["India vs Global", "India", "Global"], horizontal=True
    )

    if view == "India vs Global":
        fig = px.bar(
            with_market_labels(categories, "skill_category"),
            x="skill_category",
            y="Demand (%)",
            color="Market",
            barmode="group",
            title=f"India vs Global Category Demand ({BASIS_LABEL})",
            labels={"skill_category": "Category"},
        )
    else:
        fig = px.bar(
            categories.sort_values(PCT[view]),
            x=PCT[view],
            y="skill_category",
            orientation="h",
            title=f"{view} Skill Category Demand ({BASIS_LABEL})",
            labels={PCT[view]: f"Demand ({BASIS_LABEL})", "skill_category": "Category"},
        )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Category Demand Gap")
    fig = px.bar(
        categories.sort_values(GAP),
        x=GAP,
        y="skill_category",
        orientation="h",
        title="India minus Global (percentage points)",
        labels={GAP: "Percentage Points", "skill_category": "Category"},
    )
    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        categories[
            [
                "skill_category",
                RANK["India"],
                RANK["Global"],
                PCT["India"],
                PCT["Global"],
                GAP,
            ]
        ]
        .sort_values(RANK["India"])
        .rename(
            columns={
                "skill_category": "Category",
                RANK["India"]: "India Rank",
                RANK["Global"]: "Global Rank",
                PCT["India"]: "India %",
                PCT["Global"]: "Global %",
                GAP: "Gap (pp)",
            }
        ),
        width="stretch",
        hide_index=True,
    )


# TAB 4: MARKET OPPORTUNITIES
with tab4:
    st.subheader("Common Skills Across Both Markets")
    st.metric("Common Skills", len(common))
    st.dataframe(
        common[["skill_name", PCT["India"], PCT["Global"]]]
        .sort_values(PCT["India"], ascending=False)
        .rename(
            columns={
                "skill_name": "Skill",
                PCT["India"]: "India %",
                PCT["Global"]: "Global %",
            }
        ),
        width="stretch",
        hide_index=True,
    )

    st.markdown("---")
    st.subheader("Market-Specific Detected Skills")

    left, right = st.columns(2)
    with left:
        st.write("India Only")
        st.dataframe(
            specific.loc[
                specific["market_presence"] == "India Only",
                ["skill_name", PCT["India"]],
            ].rename(columns={"skill_name": "Skill", PCT["India"]: "India %"}),
            width="stretch",
            hide_index=True,
        )
    with right:
        st.write("Global Only")
        st.dataframe(
            specific.loc[
                specific["market_presence"] == "Global Only",
                ["skill_name", PCT["Global"]],
            ].rename(columns={"skill_name": "Skill", PCT["Global"]: "Global %"}),
            width="stretch",
            hide_index=True,
        )

    st.info(
        "Market-specific skills are detected in only one dataset. "
        "This does not prove they are absent from the other market."
    )


# TAB: PAY BY SKILL
VERDICT_COLORS = {
    "Higher pay": "#257de0",
    "No clear difference": "#8c8c8c",
    "Lower pay": "#ec4647",
}
LEVEL_ORDER = ["Entry level", "Associate", "Mid-Senior level", "Director", "Not stated"]

with tab_pay:
    st.subheader("Which Skills Come With Higher Pay?")
    undisclosed = (
        india_jobs["job_salary"].str.contains("Not Disclosed", na=False).mean()
        if "job_salary" in india_jobs
        else None
    )
    india_note = (
        f"India is not included: {undisclosed:.0%} of Naukri postings say "
        "'Not Disclosed by Recruiter'. "
        if undisclosed is not None
        else ""
    )
    st.caption(
        "Global (LinkedIn) tech postings only: full-time, salary stated in USD, "
        f"{pay_by_skill['postings_with_salary'].min()}+ postings per skill. "
        f"{india_note}The sidebar setting does not apply here."
    )

    counts = pay_by_skill["verdict"].value_counts()
    c1, c2, c3 = st.columns(3)
    c1.metric("Skills with higher pay", counts.get("Higher pay", 0))
    c2.metric("No clear difference", counts.get("No clear difference", 0))
    c3.metric("Skills with lower pay", counts.get("Lower pay", 0))

    skill_rows = pay_by_skill.set_index("skill_name")
    if "Machine Learning" in skill_rows.index:
        ml = skill_rows.loc["Machine Learning"]
        st.info(
            f"**Compare like for like.** Postings that ask for Machine Learning "
            f"advertise {ml['raw_premium_pct']:+.0f}% higher median pay. But "
            "Machine Learning appears mostly in roles and seniority levels that "
            "pay more anyway. Comparing postings with the same role and "
            f"experience level, the gap is {ml['like_for_like_premium_pct']:+.0f}%."
        )

    show_raw = st.checkbox("Also show the raw gap (not like for like)")

    pay = pay_by_skill.sort_values("like_for_like_premium_pct")
    fig = go.Figure()
    for verdict, color in VERDICT_COLORS.items():
        part = pay[pay["verdict"] == verdict]
        fig.add_trace(
            go.Scatter(
                x=part["like_for_like_premium_pct"],
                y=part["skill_name"],
                mode="markers",
                name=verdict,
                marker={"color": color, "size": 9},
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": part["interval_high_pct"]
                    - part["like_for_like_premium_pct"],
                    "arrayminus": part["like_for_like_premium_pct"]
                    - part["interval_low_pct"],
                    "color": color,
                    "thickness": 2,
                    "width": 0,
                },
                customdata=part[
                    [
                        "postings_with_salary",
                        "interval_low_pct",
                        "interval_high_pct",
                        "raw_premium_pct",
                        "median_pay_with_skill",
                    ]
                ],
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Like-for-like gap: %{x:+.1f}%<br>"
                    "95% interval: %{customdata[1]:+.1f}% to %{customdata[2]:+.1f}%<br>"
                    "Raw gap: %{customdata[3]:+.1f}%<br>"
                    "Median pay with skill: $%{customdata[4]:,.0f}<br>"
                    "Postings: %{customdata[0]}"
                    "<extra>%{fullData.name}</extra>"
                ),
            )
        )
    if show_raw:
        fig.add_trace(
            go.Scatter(
                x=pay["raw_premium_pct"],
                y=pay["skill_name"],
                mode="markers",
                name="Raw gap",
                marker={
                    "symbol": "circle-open",
                    "color": "#666666",
                    "size": 8,
                    "line": {"width": 2},
                },
                hovertemplate="<b>%{y}</b><br>Raw gap: %{x:+.1f}%<extra></extra>",
            )
        )
    fig.add_vline(x=0, line_width=1, line_color="#666666")
    fig.update_layout(
        title="Pay gap: postings with the skill vs without it (same role and level)",
        height=22 * len(pay) + 160,
        xaxis={"title": "Difference in median advertised pay", "ticksuffix": "%"},
        yaxis={
            "title": None,
            "categoryorder": "array",
            "categoryarray": pay["skill_name"].tolist(),
        },
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
        margin={"t": 110},
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Dot = gap in median pay between postings with and without the skill, "
        "compared within the same role category and experience level. Line = 95% "
        "interval. Grey means the interval includes zero, so the data cannot "
        "tell whether the skill comes with higher or lower pay."
    )

    st.dataframe(
        pay_by_skill[
            [
                "skill_name",
                "postings_with_salary",
                "median_pay_with_skill",
                "raw_premium_pct",
                "like_for_like_premium_pct",
                "interval_low_pct",
                "interval_high_pct",
                "verdict",
            ]
        ],
        column_config={
            "skill_name": "Skill",
            "postings_with_salary": "Postings",
            "median_pay_with_skill": st.column_config.NumberColumn(
                "Median Pay With Skill", format="$%,d"
            ),
            "raw_premium_pct": st.column_config.NumberColumn(
                "Raw Gap", format="%+.1f%%"
            ),
            "like_for_like_premium_pct": st.column_config.NumberColumn(
                "Like-for-Like Gap", format="%+.1f%%"
            ),
            "interval_low_pct": st.column_config.NumberColumn(
                "95% Low", format="%+.1f%%"
            ),
            "interval_high_pct": st.column_config.NumberColumn(
                "95% High", format="%+.1f%%"
            ),
            "verdict": "Verdict",
        },
        width="stretch",
        hide_index=True,
    )

    st.subheader("Median Pay by Role and Experience Level")
    levels = [lvl for lvl in LEVEL_ORDER if lvl in set(pay_by_level["level"])]
    pivot = (
        pay_by_level.pivot(index="role_category", columns="level", values="median_pay")
        .reindex(columns=levels)
        .map(lambda pay: "–" if pd.isna(pay) else f"${pay:,.0f}")
        .rename_axis(index="Role", columns=None)
    )
    st.dataframe(pivot, width="stretch")
    st.caption("Median annual advertised pay. A dash means fewer than 10 postings.")

    st.warning(
        "**This shows association, not cause.** A skill that comes with higher "
        "pay may simply appear in harder or more senior jobs within the same "
        "broad role category. Salaries are advertised ranges (midpoint used) "
        "from mostly US 2023–24 postings. Only about 30% of tech postings state "
        "a salary, and they come about twice as often from states with "
        "pay-transparency laws (such as California, New York and Washington)."
    )


# TAB 5: INDIA JOB ANALYSIS
with tab5:
    st.subheader("Indian Job Market Analysis")

    if "location" in india_jobs.columns:
        locations = (
            india_jobs["location"]
            .dropna()
            .astype(str)
            .value_counts()
            .head(15)
            .rename_axis("Location")
            .reset_index(name="Job Count")
        )
        fig = px.bar(
            locations.sort_values("Job Count"),
            x="Job Count",
            y="Location",
            orientation="h",
            title="Top 15 Job Locations in India",
        )
        st.plotly_chart(fig, width="stretch")

    st.subheader("Explore Indian Job Postings")

    roles = sorted(india_jobs["role_category_standard"].dropna().unique().tolist())
    selected_role = st.selectbox("Filter by Job Category", ["All"] + roles)

    filtered = india_jobs
    if selected_role != "All":
        filtered = india_jobs[india_jobs["role_category_standard"] == selected_role]

    st.metric("Matching Job Postings", f"{len(filtered):,}")

    display_columns = [
        col
        for col in [
            "job_title",
            "role_category_standard",
            "location",
            "job_experience_required",
            "job_salary",
            "manual_review",
        ]
        if col in filtered.columns
    ]
    st.dataframe(filtered[display_columns].head(500), width="stretch", hide_index=True)
    st.caption("Showing a maximum of 500 job postings.")


# TAB 6: ABOUT THE DATA
with tab6:
    india, glob = summary.loc["India"], summary.loc["Global"]
    tech_cov = {
        m: summary.loc[m, "tech_postings_with_skills"] / summary.loc[m, "tech_postings"]
        for m in ["India", "Global"]
    }
    review_count = (
        int(india_jobs["manual_review"].sum()) if "manual_review" in india_jobs else 0
    )

    st.subheader("Data Sources")
    st.markdown(
        f"""
| | India | Global |
|---|---|---|
| Source | [Jobs On Naukri.com](https://www.kaggle.com/datasets/promptcloud/jobs-on-naukricom) by PromptCloud (Kaggle) | [LinkedIn Job Postings (2023 - 2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) by Arsh Koneru (Kaggle) |
| Licence | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (public domain) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Period | July–August 2019 | 2023–2024 |
| Postings (after cleaning) | {india["postings"]:,} | {glob["postings"]:,} |
| Tech postings | {india["tech_postings"]:,} ({india["tech_postings"] / india["postings"]:.1%}) | {glob["tech_postings"]:,} ({glob["tech_postings"] / glob["postings"]:.1%}) |
| Skills detected from | Structured skill tags | Free-text job descriptions |
"""
    )

    st.subheader("How the Numbers Are Made")
    st.markdown(
        f"""
- **Roles** are assigned from job titles with keyword rules (Software
  Development, Data Analytics, AI & Machine Learning, IT & Infrastructure,
  Quality Assurance, or Other).
- **Tech postings.** India: a tech job title, or Naukri lists the posting
  under an "IT Software" functional area. Global: a tech job title.
- **Skills** come from a list of {len(comparison)} skills with aliases. India
  postings are matched exactly against their skill tags. Global postings are
  matched as whole words in the description, with extra rules for skill
  names that are also ordinary words (e.g. "excel in a fast-paced team",
  "networking events", "Palo Alto, CA").
- **Demand %** = postings mentioning a skill ÷ postings in the selected
  group (tech postings or all postings).
- **Rank** = position of a skill within its own market (1 = most demanded).
- **Pay gap** (global only) = difference in median advertised annual pay
  between postings with and without a skill, compared within the same role
  category and experience level, with a 95% bootstrap interval.
- **What Should I Learn?** order = each skill's demand within the role,
  divided by the demand for the role's top skill in the same market; "Both"
  averages the two markets. Most requested first, not a teaching order.
"""
    )

    st.subheader("Limitations")
    st.markdown(
        f"""
- **Compare ranks, not raw percentages.** Long global descriptions mention
  far more skills than short Indian tag lists: {tech_cov["Global"]:.0%} of
  global tech postings have a detected skill, against {tech_cov["India"]:.0%}
  in India. Global percentages therefore run higher across the board.
- **Different years.** Differences such as cloud skills ranking higher
  globally may partly reflect change between 2019 and 2023–24, not only
  differences between markets.
- **Different tech definitions.** LinkedIn has no functional-area field, so
  global tech postings rely on titles alone and may miss tech roles with
  generic titles.
- **Rule-based classification.** {review_count:,} Indian postings have
  uncertain titles and are flagged for manual review (see the India Job
  Analysis tab).
- **Free-text matching is not perfect.** Company "About us" sections are
  removed before matching, but some non-skill uses of words remain, and
  company text without a recognisable heading still counts.
- **Limited skill list.** Skills outside the list (for example Angular) are
  not measured.
- **Detected in one dataset only** does not mean a skill is absent from the
  other market.

These are observations about two datasets, not a measurement of today's job
market.
"""
    )


# FOOTER
st.markdown("---")
st.caption("Job Market Intelligence & Skill Gap Analyzer | Academic Portfolio Project")
st.caption(
    "India dataset: Naukri 2019 | Global dataset: LinkedIn 2023–2024. "
    "Classification is rule-based; India skills come from structured tags and "
    "global skills from free-text descriptions."
)
st.caption(
    "Data: [Jobs On Naukri.com](https://www.kaggle.com/datasets/promptcloud/jobs-on-naukricom) "
    "by PromptCloud (CC0) and "
    "[LinkedIn Job Postings (2023 - 2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) "
    "by Arsh Koneru ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). "
    "Processed data derived from the LinkedIn dataset is shared under CC BY-SA 4.0."
)
