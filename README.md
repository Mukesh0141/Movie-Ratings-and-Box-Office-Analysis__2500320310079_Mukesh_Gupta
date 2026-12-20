# Movie Ratings and Box-Office Analysis

## 1. Project Overview

**Movie Ratings and Box-Office Analysis** is an end-to-end data analytics project that cleans movie metadata, models it in a SQLite star schema, validates pipeline integrity, and presents insights through static charts, a Power BI report, and an interactive Streamlit web app.

- **Live Streamlit App:** [Open the Movie Ratings and Box-Office Analysis app](https://movie-ratings-and-box-office-analysis.streamlit.app/)
- **Power BI Report:** [Open the Power BI report](https://app.powerbi.com/links/o_JaE78iXo?ctid=3ad87f0e-1f93-41bd-94f4-82c37d971c88&pbi_source=linkShare&bookmarkGuid=b6cdf298-43aa-4f89-a26e-55178c855ceb) *(requires signing in to a Power BI account)*

## 2. Problem Statement

Movie ratings and box-office figures are often fragmented across nested fields and inconsistent records (zeros for missing budgets/revenues, shifted rows, duplicate IDs, and unreliable ratings with very few votes). This project cleans and reconciles the raw data, loads it into a relational star schema, and makes it easy to explore audience ratings, genres, languages, seasonality, and financial performance.

## 3. Key Results

From the current cleaned dataset, SQLite database, and pipeline validation run:

| Metric | Result |
|---|---:|
| Raw rows loaded (`movies_metadata.csv`) | 45,466 |
| Clean movie records (`movies_clean.csv`) | 44,985 |
| Rejected rows (`rejected_rows.csv`) | 481 |
| Movies with reliable ratings (10+ votes) | 22,812 |
| Average reliable rating | 6.18 / 10 |
| Movies with revenue data | 7,233 |
| Movies with both budget & revenue (profit/ROI) | 5,303 |
| Total revenue (Python & SQL) | $509,333,453,449 |
| Average revenue per movie | $70,418,008 |
| Average profit per movie | $60,069,586 |
| Median ROI `(revenue - budget) / budget` | 1.07 (+107%) |
| Profitable movies / Flops | 70.2% / 29.5% |
| Spearman corr. (rating vs. revenue) | 0.077 |
| Spearman corr. (budget vs. revenue) | 0.703 |
| Top genre by average revenue | Adventure |
| Top genre by average reliable rating | Documentary |
| Best release month by average revenue | June |
| Top profit movie | Avatar ($2,550,965,087) |
| Tables in SQLite star schema | 6 |

All pipeline validation checks in `Tests/test_pipeline.py` pass (`reports/test_results.csv`), including duplicate checks, required fields, valid value ranges, Python-vs-SQL revenue reconciliation, and dimension key integrity.

## 4. App Screenshots

| Overview & KPIs | Average Revenue by Genre |
|---|---|
| ![Dashboard overview and KPIs](app/screenshots/01_dashboard_overview_kpis.png) | ![Average box-office revenue by genre](app/screenshots/02_genre_revenue_bar.png) |

| Average Rating Over Time | Top 10 Movies by Profit |
|---|---|
| ![Average audience rating by release year](app/screenshots/03_rating_by_year_line.png) | ![Top 10 movies by profit](app/screenshots/04_top10_profit_movies.png) |

## 5. Tools and Technologies

- **Python** — data cleaning, database loading, chart generation, and automated tests
- **Pandas & NumPy** — data wrangling and statistical summaries
- **SQLite & SQL** — star-schema relational storage, indexes, checks, and analytical queries
- **Matplotlib & Seaborn** — static report charts and notebook EDA
- **Streamlit & Plotly** — deployed interactive web dashboard
- **Power BI Desktop** — interactive BI report with slicers and drill-through

## 6. Repository Structure

```text
Movie-Ratings-and-Box-Office-Analysis__2500320310079_Mukesh_Gupta/
├── app/
│   ├── screenshots/
│   │   ├── 01_dashboard_overview_kpis.png
│   │   ├── 02_genre_revenue_bar.png
│   │   ├── 03_rating_by_year_line.png
│   │   └── 04_top10_profit_movies.png
│   └── streamlit_app.py
├── data/
│   ├── raw/
│   │   └── movies_metadata.csv
│   ├── clean/
│   │   ├── movies_clean.csv
│   │   ├── movie_genres.csv
│   │   └── rejected_rows.csv
│   └── movies.db
├── docs/
│   ├── 01_Project_Definition.docx
│   ├── 02_Synopsis-Movie_Ratings_and_Box-Office_Analysis.docx
│   ├── 03_SRS-Movie_Ratings_and_Box-Office_Analysis.docx
│   ├── Data_Dictionary.xlsx
│   └── final_Report.docx
├── Power Bi/
│   └── MOVIE DETAILS & PERFORMANCE.pbix
├── reports/
│   ├── charts/
│   ├── sql_results/
│   ├── data_quality_log.csv
│   ├── genre_roi_summary.csv
│   ├── genre_summary.csv
│   ├── kpis.json
│   ├── test_results.csv
│   ├── top10_profit.csv
│   └── yearly_summary.csv
├── sql/
│   ├── schema.sql
│   └── queries.sql
├── src/
│   ├── 01_Clean_Data.py
│   ├── 02_load_sql.py
│   ├── 04_analysis_charts.py
│   └── Movie_Ratings_Box_Office_Analysis_P10.ipynb
├── Tests/
│   └── test_pipeline.py
├── LICENSE
├── README.md
└── requirements.txt
```

## 7. Database Design (Star Schema)

The SQLite database `data/movies.db` contains 6 tables:

- `dim_movie` — movie ID and cleaned title
- `dim_date` — release date calendar table (`date_key = 0` represents unknown date)
- `dim_language` — original language codes
- `dim_genre` — unique genre names
- `fact_movie_performance` — one row per movie with runtime, budget, revenue, profit, ROI `(revenue - budget) / budget`, rating, votes, and `reliable_rating`
- `bridge_movie_genre` — many-to-many bridge between movies and genres

## 8. How to Run Locally

Run all commands from the project root directory.

### Step 1: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 2: Run the data pipeline

```bash
python src/01_Clean_Data.py
python src/02_load_sql.py
python src/04_analysis_charts.py
python -u Tests/test_pipeline.py
```

Outputs are written to `data/clean/`, `data/movies.db`, and `reports/`.

### Step 3: Launch the Streamlit dashboard

```bash
streamlit run app/streamlit_app.py
```

### Step 4: Open the Power BI report

Open `Power Bi/MOVIE DETAILS & PERFORMANCE.pbix` in Power BI Desktop to explore the three report pages (**Overview**, **Genre & Movie Analysis**, and **Movie Details & Performance** drill-through).

## 9. Data Source

- **Dataset name:** The Movies Dataset (`movies_metadata.csv`)
- **Original source:** [Kaggle — The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) (derived from TMDB & GroupLens metadata)
- **License:** CC0: Public Domain (as published on Kaggle; verify original TMDB terms for commercial use)

## 10. Assumptions and Limitations

- **Currency:** Budget and revenue values are treated as nominal US dollars from the source file (not adjusted for inflation).
- **Missing values:** Budget/revenue values of `0` or `< 1,000` are treated as unknown (`NULL`), not zero, and excluded from financial averages.
- **ROI definition:** Standard net return on investment, `(revenue - budget) / budget`, so `0.0` is break-even and negative values indicate movies that did not recover their production budget (excluding marketing costs).
- **Rating reliability:** Rating averages use `reliable_rating = True` (ratings with at least 10 votes).
- **Language vs. region:** The dataset does not contain a single standardized region field, so `original_language` is used as a proxy in language/region comparisons.
- **Overlapping genres:** Movies with multiple genres are counted once per genre; do not sum genre totals together.
- **Power BI link:** Shared through an organization link requiring Power BI sign-in because public Publish to Web is disabled.

## 11. AI Usage

AI tools were used during development for explaining concepts, debugging code, structuring documentation, and refining tests. All code, data outputs, and metrics are verified against actual script executions in this repository.

## 12. License

This project is released under the [MIT License](LICENSE).
