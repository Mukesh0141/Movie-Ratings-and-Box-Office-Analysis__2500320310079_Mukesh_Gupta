-- queries.sql : 7 business queries for Movie Ratings and Box-Office Analysis
-- Written for SQLite (tested). Oracle changes are noted in the comments.
-- Rules used in every query:
--   * rating averages use reliable_rating = 1 (rating exists and votes >= 10)
--   * revenue / profit averages ignore NULLs (0 and bad values were set to NULL in cleaning)
--   * a movie with several genres is counted once in EACH genre, so genre rows overlap

-- Q1 Overall KPIs (BQ: how big is the data we can trust?)
SELECT COUNT(*)                                                    AS movies,
       SUM(CASE WHEN revenue_usd IS NOT NULL THEN 1 ELSE 0 END)    AS movies_with_revenue,
       SUM(CASE WHEN profit_usd  IS NOT NULL THEN 1 ELSE 0 END)    AS movies_with_profit,
       ROUND(AVG(CASE WHEN reliable_rating = 1 THEN rating END), 2) AS avg_rating,
       ROUND(AVG(revenue_usd), 0)                                  AS avg_revenue_usd,
       ROUND(AVG(profit_usd), 0)                                   AS avg_profit_usd
FROM fact_movie_performance;

-- Q2 BQ1: average rating and average revenue by genre
SELECT g.genre_name,
       COUNT(DISTINCT CASE WHEN f.reliable_rating = 1 THEN f.movie_id END) AS movies_rated,
       ROUND(AVG(CASE WHEN f.reliable_rating = 1 THEN f.rating END), 2)    AS avg_rating,
       COUNT(f.revenue_usd)                                                AS movies_with_revenue,
       ROUND(AVG(f.revenue_usd), 0)                                        AS avg_revenue_usd
FROM fact_movie_performance f
JOIN bridge_movie_genre b ON b.movie_id = f.movie_id
JOIN dim_genre g          ON g.genre_key = b.genre_key
GROUP BY g.genre_name
ORDER BY avg_revenue_usd DESC;

-- Q3 BQ2: do higher-rated movies earn more? (rating bands)
SELECT CASE WHEN rating < 5 THEN '1) below 5'
            WHEN rating < 6 THEN '2) 5 to 5.9'
            WHEN rating < 7 THEN '3) 6 to 6.9'
            WHEN rating < 8 THEN '4) 7 to 7.9'
            ELSE                 '5) 8 and above' END AS rating_band,
       COUNT(*)                          AS movies,
       ROUND(AVG(revenue_usd), 0)        AS avg_revenue_usd,
       ROUND(AVG(profit_usd), 0)         AS avg_profit_usd
FROM fact_movie_performance
WHERE reliable_rating = 1 AND revenue_usd IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- Q4 BQ3: top 10 movies by profit
-- Oracle: replace LIMIT 10 with FETCH FIRST 10 ROWS ONLY
SELECT m.title, d.year AS release_year, f.budget_usd, f.revenue_usd, f.profit_usd, f.rating
FROM fact_movie_performance f
JOIN dim_movie m ON m.movie_id = f.movie_id
JOIN dim_date  d ON d.date_key = f.release_date_key
WHERE f.profit_usd IS NOT NULL
ORDER BY f.profit_usd DESC
LIMIT 10;

-- Q5 BQ4: does a bigger budget mean more profit? (budget bands)
SELECT CASE WHEN budget_usd <   1000000 THEN '1) under 1M'
            WHEN budget_usd <  10000000 THEN '2) 1M to 10M'
            WHEN budget_usd <  50000000 THEN '3) 10M to 50M'
            WHEN budget_usd < 100000000 THEN '4) 50M to 100M'
            ELSE                             '5) 100M and above' END AS budget_band,
       COUNT(*)                                   AS movies,
       ROUND(AVG(profit_usd), 0)                  AS avg_profit_usd,
       ROUND(AVG(roi), 2)                         AS avg_roi,
       ROUND(100.0 * SUM(CASE WHEN profit_usd > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_profitable
FROM fact_movie_performance
WHERE profit_usd IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- Q6 BQ5: yearly trend with year-over-year revenue growth
-- Window function LAG: works on Oracle and on SQLite 3.25 or newer.
-- 2017 is left out because the source data is incomplete for that year.
WITH y AS (
    SELECT d.year,
           COUNT(*)                                                     AS movies,
           ROUND(AVG(CASE WHEN f.reliable_rating = 1 THEN f.rating END), 2) AS avg_rating,
           SUM(f.revenue_usd)                                           AS total_revenue_usd
    FROM fact_movie_performance f
    JOIN dim_date d ON d.date_key = f.release_date_key
    WHERE d.year BETWEEN 1990 AND 2016
    GROUP BY d.year
)
SELECT year, movies, avg_rating, total_revenue_usd,
       ROUND(100.0 * (total_revenue_usd - LAG(total_revenue_usd) OVER (ORDER BY year))
             / LAG(total_revenue_usd) OVER (ORDER BY year), 1) AS revenue_growth_pct
FROM y
ORDER BY year;

-- Q7 Best release months (average revenue per movie)
-- Oracle: month and month_name come from dim_date, so no date function change is needed.
SELECT d.month, d.month_name,
       COUNT(f.revenue_usd)            AS movies_with_revenue,
       ROUND(AVG(f.revenue_usd), 0)    AS avg_revenue_usd
FROM fact_movie_performance f
JOIN dim_date d ON d.date_key = f.release_date_key
WHERE d.month IS NOT NULL
GROUP BY d.month, d.month_name
ORDER BY avg_revenue_usd DESC;

-- Q8 ROI and flop rate by genre (minimum 100 movies with profit data)
SELECT g.genre_name,
       COUNT(DISTINCT f.movie_id)                                              AS movies_with_profit,
       ROUND(AVG(f.roi), 2)                                                    AS avg_roi,
       ROUND(100.0 * SUM(CASE WHEN f.profit_usd > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_profitable,
       ROUND(100.0 * SUM(CASE WHEN f.profit_usd < 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_flop
FROM fact_movie_performance f
JOIN bridge_movie_genre b ON b.movie_id = f.movie_id
JOIN dim_genre g          ON g.genre_key = b.genre_key
WHERE f.profit_usd IS NOT NULL
GROUP BY g.genre_name
HAVING COUNT(DISTINCT f.movie_id) >= 100
ORDER BY pct_flop DESC;

-- Q9 Box-office performance by original language (region proxy, minimum 40 movies with revenue)
SELECT l.language_code,
       COUNT(f.revenue_usd)                                                    AS movies_with_revenue,
       ROUND(AVG(CASE WHEN f.reliable_rating = 1 THEN f.rating END), 2)        AS avg_rating,
       ROUND(AVG(f.revenue_usd), 0)                                            AS avg_revenue_usd,
       SUM(f.revenue_usd)                                                      AS total_revenue_usd
FROM fact_movie_performance f
JOIN dim_language l ON l.language_key = f.language_key
WHERE f.revenue_usd IS NOT NULL
GROUP BY l.language_code
HAVING COUNT(f.revenue_usd) >= 40
ORDER BY avg_revenue_usd DESC;

-- Q10 Runtime bands vs. rating and revenue
SELECT CASE WHEN runtime_min <  80  THEN '1) under 80 min'
            WHEN runtime_min < 100  THEN '2) 80 to 99 min'
            WHEN runtime_min < 120  THEN '3) 100 to 119 min'
            WHEN runtime_min < 150  THEN '4) 120 to 149 min'
            ELSE                         '5) 150 min and above' END AS runtime_band,
       COUNT(*)                                                         AS movies,
       ROUND(AVG(CASE WHEN reliable_rating = 1 THEN rating END), 2)     AS avg_rating,
       COUNT(revenue_usd)                                               AS movies_with_revenue,
       ROUND(AVG(revenue_usd), 0)                                       AS avg_revenue_usd
FROM fact_movie_performance
WHERE runtime_min IS NOT NULL
GROUP BY 1
ORDER BY 1;
