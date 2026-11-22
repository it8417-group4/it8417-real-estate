-- Q1: How many completed viewings and offers does each office get per month, and what is the offer rate?
SELECT o.office_name, d.year, d.month,
       count(*) AS viewings,
       sum(CASE WHEN f.offer_made THEN 1 ELSE 0 END) AS offers,
       round(100.0 * sum(CASE WHEN f.offer_made THEN 1 ELSE 0 END) / count(*), 1) AS offer_rate_pct
FROM real_estate.gold.fact_viewing f
JOIN real_estate.gold.dim_office o ON o.office_key = f.office_key
JOIN real_estate.gold.dim_date d ON d.date_key = f.date_key
WHERE f.viewing_status = 'Completed'
GROUP BY o.office_name, d.year, d.month
ORDER BY d.year, d.month, o.office_name;

-- Q2: Which agents handle the most viewings, and what is their average offered price (agency offers only)?
SELECT a.agent_name, o.office_name,
       count(*) AS viewings,
       round(avg(f.offered_price), 0) AS avg_offered_price
FROM real_estate.gold.fact_viewing f
JOIN real_estate.gold.dim_agent a ON a.agent_key = f.agent_key
JOIN real_estate.gold.dim_office o ON o.office_key = f.office_key
GROUP BY a.agent_name, o.office_name
ORDER BY viewings DESC
LIMIT 5;

-- Q3: How long do viewings last on average, by weekday and office?
SELECT o.office_name, d.weekday_name,
       count(*) AS viewings,
       round(avg(f.duration_minutes), 1) AS avg_minutes
FROM real_estate.gold.fact_viewing f
JOIN real_estate.gold.dim_office o ON o.office_key = f.office_key
JOIN real_estate.gold.dim_date d ON d.date_key = f.date_key
GROUP BY o.office_name, d.weekday_name
ORDER BY o.office_name, avg_minutes DESC;