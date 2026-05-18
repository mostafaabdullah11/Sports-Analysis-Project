"""
Sports Analytics Dashboard
============================================================
dashboard for the three research questions:

    Q1  Does possession correlate with match outcomes?
    Q2  Are player salaries aligned with performance?
    Q3  Do older teams perform worse?

Run it with:

    streamlit run dashboard.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------
st.set_page_config(page_title="Sports Analytics Dashboard",
                   page_icon="", layout="wide")

DATA_DIR = Path(__file__).parent / "data" / "processed"
ACCENT = "#2563eb"
PALETTE = px.colors.qualitative.Set2


# ----------------------------------------------------------------------
# Data loading  (cached so the app stays fast)
# ----------------------------------------------------------------------
@st.cache_data
def load_data():
    # --- Q1: possession ---
    poss = pd.read_csv(DATA_DIR / "cleaned_possession.csv")

    def tidy_season(value):
        text = str(value)
        if "-" in text:                       # 2022-2023 -> 2022/23
            start, end = text.split("-")
            return f"{start}/{end[2:]}"
        return text

    poss["season"] = poss["season"].apply(tidy_season)
    poss["outcome_score"] = poss["outcome"].map({"Loss": 0, "Draw": 1, "Win": 2})

    # --- Q2: salaries ---
    sal = pd.read_csv(DATA_DIR / "cleaned_salaries.csv")
    sal["contributions"] = sal["goals"] + sal["assists"]

    # --- Q3: team age ---
    age = pd.read_csv(DATA_DIR / "cleaned_age.csv")
    age["age_group"] = pd.cut(age["Average_Player_Age"],
                              bins=[20, 24, 26, 28, 30, 35],
                              labels=["20-24", "24-26", "26-28", "28-30", "30+"])
    return poss, sal, age


poss_df, sal_df, age_df = load_data()


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def normal_equation(X, y):
    """Fit a linear regression with the Normal Equation. Returns weights, R²."""
    Xb = np.column_stack([X, np.ones(len(X))])
    w = np.linalg.pinv(Xb.T @ Xb) @ Xb.T @ y
    pred = Xb @ w
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else 0.0
    return w, r2


def add_trendline(fig, x, y, label="Regression line"):
    """Overlay a red least-squares line on a scatter plot."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    keep = ~(np.isnan(x) | np.isnan(y))
    if keep.sum() < 2:
        return fig
    slope, intercept = np.polyfit(x[keep], y[keep], 1)
    xs = np.array([x[keep].min(), x[keep].max()])
    fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines",
                             name=label, line=dict(color="red", width=3)))
    return fig


def style(fig, height=380, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                      showlegend=legend,
                      legend=dict(orientation="h", y=-0.2))
    return fig


# ----------------------------------------------------------------------
# Page: Overview
# ----------------------------------------------------------------------
def page_overview():
    st.title("Sports Analytics Dashboard")
    st.markdown(
        "**CSCI322 — Data Analysis Project.** An interactive look at three "
        "research questions on European football, built from real scraped data."
    )
    st.divider()

    r1 = poss_df["possession"].corr(poss_df["outcome_score"])
    r2 = sal_df["contributions"].corr(sal_df["salary"])
    r3 = age_df["Average_Player_Age"].corr(age_df["avg_points_per_match"])

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Q1 · Possession")
        st.metric("Possession ↔ Outcome", f"r = {r1:.3f}")
        st.write("Does possession time correlate with match outcomes?")
        st.caption(f"{len(poss_df):,} Premier League matches")
    with c2:
        st.subheader("Q2 · Salaries")
        st.metric("Performance ↔ Salary", f"r = {r2:.3f}")
        st.write("Are player salaries aligned with goals and assists?")
        st.caption(f"{len(sal_df):,} player-seasons · 5 leagues")
    with c3:
        st.subheader("Q3 · Team Age")
        st.metric("Age ↔ Performance", f"r = {r3:.3f}")
        st.write("Do teams with an older squad perform worse?")
        st.caption(f"{len(age_df):,} team-seasons · 5 leagues")

    st.divider()
    st.markdown(
        "**How to use it** — pick a question in the sidebar, then use the filters "
        "to slice by league or season. Every KPI and chart updates live.\n\n"
        "**Data sources** — Understat · football-data.co.uk · Transfermarkt · "
        "Capology · Premier League (Pulselive) API."
    )


# ----------------------------------------------------------------------
# Page: Q1 — Possession
# ----------------------------------------------------------------------
def page_q1():
    st.title("Q1 · Does possession correlate with match outcomes?")
    st.caption("Dataset: Premier League match possession, 2018/19 – 2023/24.")

    st.sidebar.header("Filters")
    seasons = sorted(poss_df["season"].unique())
    chosen = st.sidebar.multiselect("Season", seasons, default=seasons)
    d = poss_df[poss_df["season"].isin(chosen)] if chosen else poss_df
    if d.empty:
        st.warning("No data for the selected filters.")
        return

    r = d["possession"].corr(d["outcome_score"])
    _, r2 = normal_equation(d[["possession"]].values, d["outcome_score"].values)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Matches", f"{len(d):,}")
    k2.metric("Avg possession · Win", f"{d[d.outcome == 'Win']['possession'].mean():.1f}%")
    k3.metric("Avg possession · Loss", f"{d[d.outcome == 'Loss']['possession'].mean():.1f}%")
    k4.metric("Correlation (r)", f"{r:.3f}")
    st.divider()

    left, right = st.columns(2)
    avg = (d.groupby("outcome")["possession"].mean()
             .reindex(["Win", "Draw", "Loss"]).reset_index())
    fig = px.bar(avg, x="outcome", y="possession", color="outcome",
                 color_discrete_sequence=PALETTE, text_auto=".1f",
                 title="Average possession by outcome")
    fig.update_yaxes(range=[40, 56])
    left.plotly_chart(style(fig, legend=False), use_container_width=True)

    fig = px.box(d, x="outcome", y="possession", color="outcome",
                 category_orders={"outcome": ["Win", "Draw", "Loss"]},
                 color_discrete_sequence=PALETTE,
                 title="Possession distribution by outcome")
    right.plotly_chart(style(fig, legend=False), use_container_width=True)

    left2, right2 = st.columns(2)
    fig = px.scatter(d, x="possession", y="outcome_score", opacity=0.15,
                     color_discrete_sequence=[ACCENT],
                     title=f"Possession vs outcome (r = {r:.3f}, R² = {r2:.3f})")
    add_trendline(fig, d["possession"], d["outcome_score"])
    fig.update_yaxes(tickvals=[0, 1, 2], ticktext=["Loss", "Draw", "Win"])
    left2.plotly_chart(style(fig), use_container_width=True)

    fig = px.histogram(d, x="possession", nbins=40,
                       color_discrete_sequence=[ACCENT],
                       title="Distribution of ball possession (%)")
    right2.plotly_chart(style(fig, legend=False), use_container_width=True)

    st.info(
        "**Insight:** Winning teams average ~52% possession versus ~48% for losing "
        "teams, but the link is weak (r ≈ 0.15) — possession explains only about 2% "
        "of match outcome. It gives an edge, but does not decide matches."
    )


# ----------------------------------------------------------------------
# Page: Q2 — Salaries
# ----------------------------------------------------------------------
def page_q2():
    st.title("Q2 · Are player salaries aligned with performance?")
    st.caption("Dataset: 5 European leagues, 2018 – 2023.")

    st.sidebar.header("🔎 Filters")
    leagues = sorted(sal_df["league"].unique())
    seasons = sorted(sal_df["season"].unique())
    chosen_l = st.sidebar.multiselect("League", leagues, default=leagues)
    chosen_s = st.sidebar.multiselect("Season", seasons, default=seasons)
    d = sal_df[sal_df["league"].isin(chosen_l) & sal_df["season"].isin(chosen_s)]
    if d.empty:
        st.warning("No data for the selected filters.")
        return

    r_goals = d["goals"].corr(d["salary"])
    r_assists = d["assists"].corr(d["salary"])
    w, r2 = normal_equation(d[["goals", "assists"]].values, d["salary"].values)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Players", f"{len(d):,}")
    k2.metric("Median salary", f"€{d['salary'].median() / 1e6:.2f}M")
    k3.metric("€ per goal", f"€{w[0] / 1e3:,.0f}k")
    k4.metric("Model R²", f"{r2:.3f}")
    st.divider()

    left, right = st.columns(2)
    fig = px.scatter(d, x="goals", y="salary", opacity=0.25,
                     color_discrete_sequence=[ACCENT],
                     title=f"Goals vs salary (r = {r_goals:.3f})")
    add_trendline(fig, d["goals"], d["salary"])
    left.plotly_chart(style(fig), use_container_width=True)

    fig = px.scatter(d, x="assists", y="salary", opacity=0.25,
                     color_discrete_sequence=[ACCENT],
                     title=f"Assists vs salary (r = {r_assists:.3f})")
    add_trendline(fig, d["assists"], d["salary"])
    right.plotly_chart(style(fig), use_container_width=True)

    left2, right2 = st.columns(2)
    league_avg = (d.groupby("league")["salary"].mean()
                    .sort_values(ascending=False) / 1e6).reset_index()
    fig = px.bar(league_avg, x="league", y="salary", color="league",
                 color_discrete_sequence=PALETTE, text_auto=".2f",
                 title="Average salary by league (€M)")
    left2.plotly_chart(style(fig, legend=False), use_container_width=True)

    d_m = d.assign(salary_m=d["salary"] / 1e6)
    fig = px.histogram(d_m, x="salary_m", nbins=40,
                       color_discrete_sequence=[ACCENT],
                       title="Salary distribution (€M)")
    fig.update_xaxes(title="Annual salary (€M)")
    right2.plotly_chart(style(fig, legend=False), use_container_width=True)

    st.info(
        f"**Insight:** Each goal adds ≈ €{w[0] / 1e3:,.0f}k and each assist ≈ "
        f"€{w[1] / 1e3:,.0f}k to annual salary. Yet goals and assists together "
        f"explain only {r2 * 100:.0f}% of pay — position, reputation and transfer "
        f"fees account for the rest."
    )


# ----------------------------------------------------------------------
# Page: Q3 — Team Age
# ----------------------------------------------------------------------
def page_q3():
    st.title("Q3 · Do teams with an older squad perform worse?")
    st.caption("Dataset: team-season records, 5 European leagues, 2018 – 2023.")

    st.sidebar.header("🔎 Filters")
    seasons = sorted(age_df["season"].unique())
    chosen = st.sidebar.multiselect("Season", seasons, default=seasons)
    d = age_df[age_df["season"].isin(chosen)] if chosen else age_df
    if d.empty:
        st.warning("No data for the selected filters.")
        return

    r = d["Average_Player_Age"].corr(d["avg_points_per_match"])
    _, r2 = normal_equation(d[["Average_Player_Age"]].values,
                            d["avg_points_per_match"].values)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Team-seasons", f"{len(d):,}")
    k2.metric("Avg squad age", f"{d['Average_Player_Age'].mean():.1f} yrs")
    k3.metric("Avg points / match", f"{d['avg_points_per_match'].mean():.2f}")
    k4.metric("Correlation (r)", f"{r:.3f}")
    st.divider()

    left, right = st.columns(2)
    fig = px.scatter(d, x="Average_Player_Age", y="avg_points_per_match",
                     opacity=0.4, color_discrete_sequence=[ACCENT],
                     title=f"Age vs points (r = {r:.3f}, R² = {r2:.3f})")
    add_trendline(fig, d["Average_Player_Age"], d["avg_points_per_match"])
    left.plotly_chart(style(fig), use_container_width=True)

    grp = (d.dropna(subset=["age_group"])
             .groupby("age_group", observed=True)["avg_points_per_match"]
             .mean().reset_index())
    fig = px.bar(grp, x="age_group", y="avg_points_per_match", color="age_group",
                 color_discrete_sequence=PALETTE, text_auto=".2f",
                 title="Average points per match by squad age group")
    right.plotly_chart(style(fig, legend=False), use_container_width=True)

    left2, right2 = st.columns(2)
    fig = px.histogram(d, x="Average_Player_Age", nbins=20,
                       color_discrete_sequence=[ACCENT],
                       title="Distribution of squad average age")
    left2.plotly_chart(style(fig, legend=False), use_container_width=True)

    fig = px.box(d.dropna(subset=["age_group"]), x="age_group",
                 y="avg_points_per_match", color="age_group",
                 color_discrete_sequence=PALETTE,
                 title="Performance spread by age group")
    right2.plotly_chart(style(fig, legend=False), use_container_width=True)

    st.info(
        "**Insight:** Squad age and performance are essentially unrelated "
        "(r ≈ 0.07, R² < 0.01). The hypothesis that older teams perform worse is "
        "not supported — if anything, experienced squads do slightly better."
    )


# ----------------------------------------------------------------------
# Navigation
# ----------------------------------------------------------------------
PAGES = {
    "Overview": page_overview,
    "Possession": page_q1,
    "Salaries": page_q2,
    "Team Age": page_q3,
}

st.sidebar.title("Navigation")
choice = st.sidebar.radio("Go to", list(PAGES.keys()))
st.sidebar.divider()
PAGES[choice]()
st.sidebar.divider()
st.sidebar.caption("CSCI322 · Sports Analytics Project")
