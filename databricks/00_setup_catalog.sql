-- 00_setup_catalog.sql
-- IT8417 Multi-Database Integration Project · Appendix H Real Estate Listings
-- Owner: Ahmed (S2) · Week 1, Task 1
-- Purpose: create the project catalog and the three medallion schemas
--          in the group Databricks Free Edition workspace.
-- Run in: SQL Editor, compute = Serverless Starter Warehouse.
-- Safe to re-run (IF NOT EXISTS).

-- One catalog keeps all project data separate from the default "workspace" catalog.
CREATE CATALOG IF NOT EXISTS real_estate;

-- bronze  : raw copy of both Supabase schemas, no changes
-- staging : typed, cleansed, reconciled data
-- gold    : star schema used by the dashboard
CREATE SCHEMA IF NOT EXISTS real_estate.bronze
  COMMENT 'Raw copy of both Supabase schemas, no changes (S2)';
CREATE SCHEMA IF NOT EXISTS real_estate.staging
  COMMENT 'Typed, cleansed, reconciled data (S2)';
CREATE SCHEMA IF NOT EXISTS real_estate.gold
  COMMENT 'Star schema: fact_viewing + dims (S3)';

-- Check: expect bronze, default, gold, information_schema, staging
SHOW SCHEMAS IN real_estate;