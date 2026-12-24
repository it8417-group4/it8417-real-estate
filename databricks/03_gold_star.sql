-- Databricks notebook source
CREATE SCHEMA IF NOT EXISTS real_estate.gold;

CREATE OR REPLACE TABLE real_estate.gold.dim_office AS
SELECT * FROM VALUES
  (1, 'agency'),
  (2, 'franchise')
AS t(office_key, office_name);

-- COMMAND ----------

CREATE OR REPLACE TABLE real_estate.gold.dim_date AS
SELECT
  CAST(date_format(d, 'yyyyMMdd') AS INT) AS date_key,
  d AS full_date,
  year(d) AS year,
  month(d) AS month,
  date_format(d, 'EEEE') AS weekday_name
FROM (
  SELECT explode(sequence(lo, hi, interval 1 day)) AS d
  FROM (SELECT min(viewing_date) AS lo, max(viewing_date) AS hi
        FROM real_estate.staging.stg_viewing)
);

-- COMMAND ----------

CREATE OR REPLACE TABLE real_estate.gold.dim_property AS
SELECT
  row_number() OVER (ORDER BY canonical_property_id) AS property_key,
  canonical_property_id,
  address, city, property_type, bedrooms, area_sqm, asking_price, construction_year,
  in_both_offices
FROM real_estate.staging.stg_property;

-- COMMAND ----------

CREATE OR REPLACE TABLE real_estate.gold.dim_agent AS
SELECT
  row_number() OVER (ORDER BY canonical_agent_id) AS agent_key,
  canonical_agent_id,
  agent_name, email, phone, office_name, license_number,
  name_only, in_both_offices
FROM real_estate.staging.stg_agent;

-- COMMAND ----------

CREATE OR REPLACE TABLE real_estate.gold.fact_viewing AS
SELECT
  v.source_office,
  v.source_id,
  d.date_key,
  o.office_key,
  p.property_key,
  a.agent_key,
  v.duration_minutes,
  v.offer_made,
  v.offered_price,
  v.price_at_viewing,
  v.viewing_status
FROM real_estate.staging.stg_viewing v
LEFT JOIN real_estate.gold.dim_date d ON d.full_date = v.viewing_date
LEFT JOIN real_estate.gold.dim_office o ON o.office_name = v.source_office
LEFT JOIN real_estate.gold.dim_property p ON p.canonical_property_id = v.canonical_property_id
LEFT JOIN real_estate.gold.dim_agent a ON a.canonical_agent_id = v.canonical_agent_id;
