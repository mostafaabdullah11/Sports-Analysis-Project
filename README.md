# Sports Analytics — Data Analysis Project

A data-analysis project on European football. We collect real-world data by
scraping six online sources, clean and integrate it, then answer three
research questions with statistics, visualisation, and an interactive dashboard.

## Research Questions

1. **Possession** — Does possession time correlate with match outcomes in football leagues?
2. **Salaries** — Are player salaries aligned with individual performance (goals, assists)?
3. **Team Age** — Do teams with a higher average player age perform worse?

## Key Results

| Question | Method | Result |
|----------|--------|--------|
| Q1 · Possession | Correlation + Linear Regression | r = 0.148, R² = 0.022 — weak; possession explains ~2% of outcome |
| Q2 · Salaries | Multiple Linear Regression | r = 0.380, R² = 0.145; +€291k per goal, +€320k per assist |
| Q3 · Team Age | Correlation + Linear Regression | r = 0.067, R² = 0.004 — no relationship between squad age and performance |

## Data Sources

| Source | Data collected | Method |
|--------|----------------|--------|
| Understat | Player season stats, match results, team-match history | JSON endpoint + session cookie |
| FBref | Match possession, player goals/assists & wages, squad age | HTML tables via Selenium |
| Capology | Player annual salaries | Regex extraction from page HTML |
| Premier League (Pulselive API) | Match possession % | REST API (3 endpoints) |
| football-data.co.uk | Match results and statistics | Direct CSV download |
| Transfermarkt | Squad size, average age, market value | HTML table parsing (BeautifulSoup) |

The three analyses draw on Understat, Capology, FBref and the Premier League
API; football-data.co.uk and Transfermarkt were also collected as part of the
wider scraping effort.

Over **85,000 raw records** across a dozen CSV files, scraped with retry and
rate-limit handling.

## Project Structure

```
DA/
├── data/
│   ├── raw/             # scraped source CSVs
│   └── processed/       # cleaned datasets used by the analysis
├── notebooks/
│   ├── data collection/ # notebook 01 + Selenium scraper scripts
│   ├── preprocessing/   # 02–04: cleaning, integration, transformation
│   ├── visualisation/   # 05–07: exploratory charts (EDA)
│   └── analysis/        # 08–10: correlation and regression
├── dashboard.py         # interactive Streamlit dashboard
├── Football_Analytics_Report (1).docx        # full written report
├── Football_Analytics_Presentation (2).pptx  # slide deck
├── requirements.txt
└── README.md
```

Notebooks are numbered in run order: **01 → 10**.

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the notebooks (optional — outputs are already saved)
Open Jupyter and run the notebooks in numeric order, `01` through `10`.
`data collection` → `preprocessing` → `visualisation` → `analysis`.

### 3. Launch the interactive dashboard
```bash
streamlit run dashboard.py
```
The dashboard opens in your browser with a sidebar to switch between
questions and filter by league/season. All KPIs and charts update live.

## Methods

- **Correlation** — `df.corr()` (Pearson r)
- **Linear Regression** — Normal Equation, W = (XᵀX)⁻¹XᵀY

## Team

| Name | Student ID |
|------|------------|
| Mostafa Abdullah Ahmed | 241002078 |
| Ahmed Shaban Mohamed | 231001388 |
| Hassan Medhat Khedr | 241002046 |
| Farha Wael Abdraboh | 241002092 |


## Tools

Python · pandas · NumPy · matplotlib · seaborn · Plotly · Streamlit
