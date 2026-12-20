from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ---------------------------------------------------------
# Page configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Movie Ratings & Box-Office Analysis",
    page_icon="🎬",
    layout="wide",
)

st.title("🎬 Movie Ratings and Box-Office Analysis")
st.write(
    "Explore how movie ratings, genres, release years, budgets, and "
    "box-office performance are related."
)

# ---------------------------------------------------------
# Locate project files
# ---------------------------------------------------------
# Expected project structure:
# project/
# ├── app/
# │   └── streamlit_app.py
# └── data/
#     └── clean/
#         ├── movies_clean.csv
#         └── movie_genres.csv

APP_DIR = Path(__file__).resolve().parent
PROJECT_DIR = APP_DIR.parent
DATA_DIR = PROJECT_DIR / "data" / "clean"

FACT_FILE = DATA_DIR / "movies_clean.csv"
GENRE_FILE = DATA_DIR / "movie_genres.csv"


@st.cache_data
def load_data(fact_path: str, genre_path: str):
    """Read the cleaned movie fact table and the movie-genre bridge table."""
    movies_df = pd.read_csv(fact_path)
    genres_df = pd.read_csv(genre_path) if Path(genre_path).exists() else pd.DataFrame()

    # Standardize key text fields.
    if "title" in movies_df.columns:
        movies_df["title"] = movies_df["title"].fillna("Untitled").astype(str)

    # Convert numeric columns safely.
    numeric_columns = [
        "release_year", "vote_average", "vote_count", "budget",
        "revenue", "profit_usd", "roi", "runtime"
    ]
    for column in numeric_columns:
        if column in movies_df.columns:
            movies_df[column] = pd.to_numeric(movies_df[column], errors="coerce")

    if not genres_df.empty:
        if "movie_id" not in genres_df.columns or "genre" not in genres_df.columns:
            raise ValueError(
                "movie_genres.csv must contain the columns 'movie_id' and 'genre'."
            )
        genres_df["movie_id"] = genres_df["movie_id"].astype(str)
        genres_df["genre"] = genres_df["genre"].fillna("Unknown").astype(str).str.strip()
        genres_df = genres_df.drop_duplicates(subset=["movie_id", "genre"])

    if "id" in movies_df.columns:
        movies_df["id"] = movies_df["id"].astype(str)

    return movies_df, genres_df


# ---------------------------------------------------------
# Check required files and load data
# ---------------------------------------------------------
if not FACT_FILE.exists():
    st.error(
        "The cleaned movie fact file was not found.\n\n"
        f"Expected location: `{FACT_FILE}`\n\n"
        "Run the data-cleaning notebook/script first and make sure "
        "`movies_clean.csv` is saved in `data/clean/`."
    )
    st.stop()

try:
    movies, movie_genres = load_data(str(FACT_FILE), str(GENRE_FILE))
except Exception as error:
    st.error(f"Could not load the cleaned data: {error}")
    st.stop()

required_columns = {"id", "title"}
missing_required = required_columns - set(movies.columns)
if missing_required:
    st.error(
        "The fact file is missing required columns: "
        + ", ".join(sorted(missing_required))
    )
    st.stop()

# Ensure the dashboard has a predictable numeric profit column.
if "profit_usd" not in movies.columns:
    if {"revenue", "budget"}.issubset(movies.columns):
        movies["profit_usd"] = movies["revenue"] - movies["budget"]
    else:
        movies["profit_usd"] = pd.NA

# ---------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------
st.sidebar.header("Filter movies")

filtered = movies.copy()

# Genre filter: use the bridge table because one movie can have
# more than one genre.
if not movie_genres.empty:
    genre_options = sorted(movie_genres["genre"].dropna().unique().tolist())
    selected_genres = st.sidebar.multiselect(
        "Genre",
        options=genre_options,
        default=[],
        help="Leave empty to include all genres.",
    )

    if selected_genres:
        selected_ids = movie_genres.loc[
            movie_genres["genre"].isin(selected_genres), "movie_id"
        ].unique()
        filtered = filtered[filtered["id"].isin(selected_ids)].copy()
else:
    st.sidebar.info(
        "Genre filter is unavailable because data/clean/movie_genres.csv "
        "was not found."
    )
    selected_genres = []

# Release-year filter.
if "release_year" in filtered.columns and filtered["release_year"].notna().any():
    year_values = filtered["release_year"].dropna()
    min_year = int(year_values.min())
    max_year = int(year_values.max())

    if min_year < max_year:
        selected_years = st.sidebar.slider(
            "Release year",
            min_value=min_year,
            max_value=max_year,
            value=(min_year, max_year),
        )
        filtered = filtered[
            filtered["release_year"].between(selected_years[0], selected_years[1])
        ].copy()
    else:
        st.sidebar.caption(f"Release year available: {min_year}")
else:
    st.sidebar.caption("Release-year filter unavailable.")

# Reliable-rating toggle (consistent with SQL queries and static charts).
if "reliable_rating" in filtered.columns:
    filtered["reliable_rating"] = (
        filtered["reliable_rating"].astype(str).str.lower().isin(["true", "1", "yes"])
    )
    only_reliable = st.sidebar.toggle(
        "Reliable ratings only (10+ votes)",
        value=True,
        help="Matches SQL and chart rules by excluding ratings with fewer than 10 votes.",
    )
    if only_reliable:
        filtered = filtered[filtered["reliable_rating"]].copy()

# Rating filter.
if "vote_average" in filtered.columns and filtered["vote_average"].notna().any():
    rating_values = filtered["vote_average"].dropna()
    rating_min = float(rating_values.min())
    rating_max = float(rating_values.max())

    if rating_min < rating_max:
        selected_rating = st.sidebar.slider(
            "Audience rating",
            min_value=0.0,
            max_value=10.0,
            value=(max(0.0, rating_min), min(10.0, rating_max)),
            step=0.1,
        )
        filtered = filtered[
            filtered["vote_average"].between(selected_rating[0], selected_rating[1])
            | filtered["vote_average"].isna()
        ].copy()
    else:
        st.sidebar.caption(f"Rating available: {rating_min:.1f}")
else:
    st.sidebar.caption("Rating filter unavailable.")

st.sidebar.markdown("---")
st.sidebar.caption("Clear a filter's selection or use its full range to see all records.")

def format_money(value) -> str:
    """Format large USD figures compactly so KPI tiles never truncate."""
    if pd.isna(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    abs_val = abs(float(value))
    if abs_val >= 1e9:
        return f"{sign}${abs_val / 1e9:,.1f}B"
    if abs_val >= 1e6:
        return f"{sign}${abs_val / 1e6:,.1f}M"
    if abs_val >= 1e3:
        return f"{sign}${abs_val / 1e3:,.1f}K"
    return f"{sign}${abs_val:,.0f}"


MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LANG_NAMES = {
    "en": "English", "fr": "French", "hi": "Hindi", "ru": "Russian",
    "es": "Spanish", "ja": "Japanese", "it": "Italian", "de": "German",
    "ko": "Korean", "zh": "Chinese", "cn": "Cantonese", "ta": "Tamil",
    "pt": "Portuguese", "sv": "Swedish", "nl": "Dutch", "unknown": "Unknown",
}


# ---------------------------------------------------------
# KPI tiles
# ---------------------------------------------------------
movie_count = filtered["id"].nunique()

average_rating = (
    filtered["vote_average"].mean()
    if "vote_average" in filtered.columns else pd.NA
)
total_revenue = (
    filtered["revenue"].sum(min_count=1)
    if "revenue" in filtered.columns else pd.NA
)
total_profit = filtered["profit_usd"].sum(min_count=1)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric("Movies", f"{movie_count:,.0f}")
kpi2.metric(
    "Average audience rating",
    f"{average_rating:.2f}/10" if pd.notna(average_rating) else "N/A",
)
kpi3.metric(
    "Total box-office revenue",
    format_money(total_revenue),
    help=f"${total_revenue:,.0f}" if pd.notna(total_revenue) else None,
)
kpi4.metric(
    "Total profit",
    format_money(total_profit),
    help=f"${total_profit:,.0f}" if pd.notna(total_profit) else None,
)

st.caption(
    "Data source: The Movies Dataset – movies_metadata.csv "
    "(cleaned project data in data/clean/)."
)

if filtered.empty:
    st.warning("No movies match the selected filters. Change or clear the sidebar filters.")
    st.stop()

# ---------------------------------------------------------
# Dashboard tabs
# ---------------------------------------------------------
tab_overview, tab_financials, tab_genres, tab_explorer = st.tabs([
    "Overview",
    "Financials & Seasonality",
    "Genres & Languages",
    "Movie Explorer",
])

with tab_overview:
    # -----------------------------------------------------
    # Chart 1: Average revenue by genre
    # -----------------------------------------------------
    st.subheader("1. Average Box-Office Revenue by Genre")

    if not movie_genres.empty and "revenue" in filtered.columns:
        chart_genres = movie_genres[
            movie_genres["movie_id"].isin(filtered["id"])
        ].merge(
            filtered[["id", "revenue"]],
            left_on="movie_id",
            right_on="id",
            how="inner",
        )

        genre_revenue = (
            chart_genres.groupby("genre", as_index=False)
            .agg(
                average_revenue=("revenue", "mean"),
                movie_count=("movie_id", "nunique"),
            )
            .dropna(subset=["average_revenue"])
            .sort_values("average_revenue", ascending=False)
            .head(12)
        )

        if not genre_revenue.empty:
            fig_genre = px.bar(
                genre_revenue.sort_values("average_revenue"),
                x="average_revenue",
                y="genre",
                orientation="h",
                hover_data={"movie_count": True, "average_revenue": ":,.0f"},
                labels={
                    "average_revenue": "Average revenue (USD)",
                    "genre": "Genre",
                    "movie_count": "Movies",
                },
                title="Top genres by average revenue",
            )
            st.plotly_chart(fig_genre, width="stretch")
            st.caption(
                "Genre groups overlap: a movie with multiple genres appears in each "
                "of its genre groups. Do not add genre-level counts or revenues together."
            )
        else:
            st.info("There are no valid revenue values for the selected movies.")
    else:
        st.info("Genre chart requires movie_genres.csv and a revenue column.")

    # -----------------------------------------------------
    # Chart 2: Average rating by release year
    # -----------------------------------------------------
    st.subheader("2. Average Audience Rating by Release Year")

    if {"release_year", "vote_average"}.issubset(filtered.columns):
        yearly_ratings = (
            filtered.dropna(subset=["release_year", "vote_average"])
            .groupby("release_year", as_index=False)
            .agg(
                average_rating=("vote_average", "mean"),
                movie_count=("id", "nunique"),
            )
            .sort_values("release_year")
        )

        if not yearly_ratings.empty:
            yearly_ratings["release_year"] = yearly_ratings["release_year"].astype(int)
            fig_year = px.line(
                yearly_ratings,
                x="release_year",
                y="average_rating",
                markers=True,
                hover_data={"movie_count": True, "average_rating": ":.2f"},
                labels={
                    "release_year": "Release year",
                    "average_rating": "Average rating",
                    "movie_count": "Movies",
                },
                title="Average rating over time",
            )
            fig_year.update_yaxes(range=[0, 10])
            st.plotly_chart(fig_year, width="stretch")
        else:
            st.info("No rating and release-year values are available for this selection.")
    else:
        st.info("Yearly rating chart requires release_year and vote_average columns.")

    # -----------------------------------------------------
    # Chart 3: Top 10 movies by profit
    # -----------------------------------------------------
    st.subheader("3. Top 10 Movies by Profit")

    profit_data = filtered.dropna(subset=["profit_usd"]).copy()
    if not profit_data.empty:
        top_movies = (
            profit_data.sort_values("profit_usd", ascending=False)
            .head(10)
            .sort_values("profit_usd", ascending=True)
        )

        fig_profit = px.bar(
            top_movies,
            x="profit_usd",
            y="title",
            orientation="h",
            hover_data={
                "budget": ":,.0f" if "budget" in top_movies.columns else False,
                "revenue": ":,.0f" if "revenue" in top_movies.columns else False,
                "profit_usd": ":,.0f",
            },
            labels={
                "profit_usd": "Profit (USD)",
                "title": "Movie",
            },
            title="Highest-profit movies in the filtered selection",
        )
        st.plotly_chart(fig_profit, width="stretch")
    else:
        st.info(
            "Profit chart is unavailable because no selected movies have a valid "
            "profit value (both budget and revenue are needed)."
        )

with tab_financials:
    # -----------------------------------------------------
    # Budget vs. Revenue scatter plot
    # -----------------------------------------------------
    st.subheader("Budget vs. Box-Office Revenue")

    fin_df = filtered.dropna(subset=["budget", "revenue"]).copy()
    if not fin_df.empty:
        use_log = st.checkbox("Use log scale", value=True, key="fin_log_scale")
        fin_df["outcome"] = fin_df["profit_usd"].apply(
            lambda p: "Profitable" if p > 0 else ("Break-even" if p == 0 else "Flop")
        )
        fig_scatter = px.scatter(
            fin_df,
            x="budget",
            y="revenue",
            color="outcome",
            color_discrete_map={
                "Profitable": "#2E86AB",
                "Break-even": "#7F7F7F",
                "Flop": "#C0392B",
            },
            hover_name="title",
            hover_data={
                "release_year": True,
                "budget": ":,.0f",
                "revenue": ":,.0f",
                "profit_usd": ":,.0f",
                "roi": ":.2f",
            },
            log_x=use_log,
            log_y=use_log,
            labels={
                "budget": "Budget (USD)",
                "revenue": "Revenue (USD)",
                "outcome": "Outcome",
            },
            title="Production budget vs. revenue (colored by profitability)",
            opacity=0.65,
        )
        min_val = float(min(fin_df["budget"].min(), fin_df["revenue"].min()))
        max_val = float(max(fin_df["budget"].max(), fin_df["revenue"].max()))
        fig_scatter.add_shape(
            type="line",
            x0=min_val,
            y0=min_val,
            x1=max_val,
            y1=max_val,
            line={"color": "gray", "dash": "dash", "width": 1},
        )
        st.plotly_chart(fig_scatter, width="stretch")
        st.caption(
            "Points above the dashed line recovered their production budget; "
            "points below did not (marketing costs are excluded)."
        )
    else:
        st.info("No movies with both budget and revenue match the current filters.")

    # -----------------------------------------------------
    # Monthly release seasonality chart
    # -----------------------------------------------------
    st.subheader("Average Revenue by Release Month")

    if {"release_date", "revenue"}.issubset(filtered.columns):
        month_df = filtered.dropna(subset=["release_date", "revenue"]).copy()
        month_df["release_month"] = pd.to_datetime(
            month_df["release_date"], errors="coerce"
        ).dt.month
        monthly = (
            month_df.dropna(subset=["release_month"])
            .groupby("release_month", as_index=False)
            .agg(
                average_revenue=("revenue", "mean"),
                movie_count=("id", "nunique"),
            )
            .sort_values("release_month")
        )
        if not monthly.empty:
            monthly["month_name"] = monthly["release_month"].astype(int).map(
                lambda m: MONTH_NAMES[m - 1]
            )
            fig_month = px.line(
                monthly,
                x="month_name",
                y="average_revenue",
                markers=True,
                hover_data={"movie_count": True, "average_revenue": ":,.0f"},
                labels={
                    "month_name": "Release month (all years combined)",
                    "average_revenue": "Average revenue (USD)",
                    "movie_count": "Movies",
                },
                title="Box-office seasonality by calendar release month",
            )
            fig_month.update_xaxes(categoryorder="array", categoryarray=MONTH_NAMES)
            st.plotly_chart(fig_month, width="stretch")
        else:
            st.info("No valid release dates and revenues match the current filters.")
    else:
        st.info("Seasonality chart requires release_date and revenue columns.")

with tab_genres:
    # -----------------------------------------------------
    # Original language breakdown (region proxy)
    # -----------------------------------------------------
    st.subheader("Average Revenue by Original Language")

    if {"original_language", "revenue"}.issubset(filtered.columns):
        min_lang_movies = st.slider(
            "Minimum movies with revenue per language",
            min_value=5,
            max_value=100,
            value=40,
            step=5,
            key="min_lang_movies",
        )
        lang_df = (
            filtered.dropna(subset=["revenue"])
            .assign(original_language=lambda d: d["original_language"].fillna("unknown"))
            .groupby("original_language", as_index=False)
            .agg(
                average_revenue=("revenue", "mean"),
                movie_count=("id", "nunique"),
            )
        )
        lang_df = lang_df[lang_df["movie_count"] >= min_lang_movies].sort_values(
            "average_revenue", ascending=True
        )
        if not lang_df.empty:
            lang_df["language_label"] = lang_df["original_language"].map(
                lambda c: LANG_NAMES.get(c, c)
            )
            fig_lang = px.bar(
                lang_df,
                x="average_revenue",
                y="language_label",
                orientation="h",
                hover_data={"movie_count": True, "average_revenue": ":,.0f"},
                labels={
                    "average_revenue": "Average revenue (USD)",
                    "language_label": "Original language",
                    "movie_count": "Movies",
                },
                title="Average revenue by original language (region proxy)",
            )
            st.plotly_chart(fig_lang, width="stretch")
        else:
            st.info("No languages meet the selected minimum movie count.")
    else:
        st.info("Language chart requires original_language and revenue columns.")

    # -----------------------------------------------------
    # Flop rate by genre (profit < 0)
    # -----------------------------------------------------
    st.subheader("Flop Rate by Genre (% With Revenue Below Budget)")

    if not movie_genres.empty and "profit_usd" in filtered.columns:
        profit_filtered = filtered.dropna(subset=["profit_usd"]).copy()
        if not profit_filtered.empty:
            overall_flop_pct = float((profit_filtered["profit_usd"] < 0).mean() * 100)
            genre_profit = movie_genres[
                movie_genres["movie_id"].isin(profit_filtered["id"])
            ].merge(
                profit_filtered[["id", "profit_usd"]],
                left_on="movie_id",
                right_on="id",
                how="inner",
            )
            flop_df = (
                genre_profit.assign(is_flop=lambda d: d["profit_usd"] < 0)
                .groupby("genre", as_index=False)
                .agg(
                    flop_pct=("is_flop", lambda s: float(s.mean() * 100)),
                    movie_count=("movie_id", "nunique"),
                )
            )
            flop_df = flop_df[flop_df["movie_count"] >= 30].sort_values(
                "flop_pct", ascending=True
            )
            if not flop_df.empty:
                flop_df["vs_average"] = flop_df["flop_pct"].apply(
                    lambda v: "Above average risk" if v > overall_flop_pct else "Below average risk"
                )
                fig_flop = px.bar(
                    flop_df,
                    x="flop_pct",
                    y="genre",
                    color="vs_average",
                    color_discrete_map={
                        "Above average risk": "#C0392B",
                        "Below average risk": "#7F7F7F",
                    },
                    orientation="h",
                    hover_data={"movie_count": True, "flop_pct": ":.1f"},
                    labels={
                        "flop_pct": "Movies with revenue < budget (%)",
                        "genre": "Genre",
                        "movie_count": "Movies",
                        "vs_average": "Risk",
                    },
                    title="Share of movies that lost money by genre (n >= 30)",
                )
                fig_flop.add_vline(
                    x=overall_flop_pct,
                    line_dash="dash",
                    line_color="white",
                    annotation_text=f"Overall: {overall_flop_pct:.1f}%",
                )
                st.plotly_chart(fig_flop, width="stretch")
            else:
                st.info("No genres have at least 30 movies with profit data for this selection.")
        else:
            st.info("No profit data available for the selected filters.")
    else:
        st.info("Flop-rate chart requires movie_genres.csv and profit data.")

with tab_explorer:
    # -----------------------------------------------------
    # Movie search and detail card
    # -----------------------------------------------------
    st.subheader("Search & Inspect Individual Movies")

    search_query = st.text_input(
        "Search by movie title",
        placeholder="e.g. Toy Story, Avatar, Inception...",
        key="movie_search_input",
    ).strip()

    explorer_df = filtered.copy()
    if search_query:
        explorer_df = explorer_df[
            explorer_df["title"].str.contains(search_query, case=False, na=False)
        ].copy()

    if not explorer_df.empty:
        preview_titles = explorer_df.sort_values(
            "vote_count" if "vote_count" in explorer_df.columns else "title",
            ascending=False,
            na_position="last",
        ).head(200)
        option_labels = [
            f"{row.title} ({int(row.release_year) if pd.notna(row.release_year) else 'N/A'}) — ID {row.id}"
            for row in preview_titles.itertuples()
        ]
        selected_label = st.selectbox(
            "Select a movie to inspect details (top 200 matches by vote count)",
            options=option_labels,
            key="movie_detail_select",
        )
        selected_id = selected_label.rsplit("ID ", 1)[-1]
        detail = explorer_df[explorer_df["id"] == selected_id].iloc[0]

        with st.container(border=True):
            st.markdown(f"### {detail['title']}")
            d1, d2, d3, d4, d5 = st.columns(5)
            d1.metric(
                "Release Year",
                str(int(detail["release_year"])) if "release_year" in detail and pd.notna(detail["release_year"]) else "N/A",
            )
            d2.metric(
                "Rating",
                f"{detail['vote_average']:.1f}/10" if "vote_average" in detail and pd.notna(detail["vote_average"]) else "N/A",
            )
            d3.metric("Budget", format_money(detail.get("budget")))
            d4.metric("Revenue", format_money(detail.get("revenue")))
            d5.metric(
                "ROI",
                f"{detail['roi'] * 100:,.0f}%" if "roi" in detail and pd.notna(detail["roi"]) else "N/A",
            )
            movie_genre_list = (
                movie_genres.loc[movie_genres["movie_id"] == selected_id, "genre"].tolist()
                if not movie_genres.empty else []
            )
            lang_code = detail.get("original_language", "unknown")
            runtime_val = detail.get("runtime")
            runtime_text = f"{int(runtime_val)} min" if pd.notna(runtime_val) else "N/A"
            votes_val = detail.get("vote_count")
            votes_text = f"{int(votes_val):,}" if pd.notna(votes_val) else "N/A"
            st.caption(
                f"Genres: {', '.join(movie_genre_list) if movie_genre_list else 'N/A'}  |  "
                f"Language: {LANG_NAMES.get(lang_code, lang_code)}  |  "
                f"Runtime: {runtime_text}  |  "
                f"Votes: {votes_text}"
            )
    else:
        st.info("No movies match your search query under the current sidebar filters.")

    st.markdown("---")
    # -----------------------------------------------------
    # Data table
    # -----------------------------------------------------
    display_columns = [
        column for column in [
            "id", "title", "release_year", "original_language",
            "vote_average", "vote_count", "budget", "revenue", "profit_usd", "roi"
        ]
        if column in explorer_df.columns
    ]
    st.dataframe(
        explorer_df[display_columns].sort_values(
            "release_year", ascending=False, na_position="last"
        ),
        width="stretch",
        hide_index=True,
    )
    if not explorer_df.empty:
        csv_bytes = (
            explorer_df[display_columns]
            .sort_values("release_year", ascending=False, na_position="last")
            .to_csv(index=False)
            .encode("utf-8")
        )
        st.download_button(
            label=f"Download filtered movies as CSV ({len(explorer_df):,} rows)",
            data=csv_bytes,
            file_name="filtered_movies.csv",
            mime="text/csv",
            key="download_filtered_csv",
        )

st.caption(
    f"Showing {len(filtered):,} filtered movie records. "
    "Financial KPIs and the profit chart use available financial values; "
    "missing budget/revenue records are not treated as zero."
)
