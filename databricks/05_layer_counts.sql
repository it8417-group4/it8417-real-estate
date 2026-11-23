--Reference run: row count of every table, layer by layer
SELECT 'bronze' AS layer, 'agency_listings__agent' AS table_name, count(*) AS row_count FROM real_estate.bronze.agency_listings__agent
UNION ALL SELECT 'bronze', 'agency_listings__listing', count(*) FROM real_estate.bronze.agency_listings__listing
UNION ALL SELECT 'bronze', 'agency_listings__property', count(*) FROM real_estate.bronze.agency_listings__property
UNION ALL SELECT 'bronze', 'agency_listings__viewing', count(*) FROM real_estate.bronze.agency_listings__viewing
UNION ALL SELECT 'bronze', 'franchise_office__prospect', count(*) FROM real_estate.bronze.franchise_office__prospect
UNION ALL SELECT 'bronze', 'franchise_office__realtor', count(*) FROM real_estate.bronze.franchise_office__realtor
UNION ALL SELECT 'bronze', 'franchise_office__showing', count(*) FROM real_estate.bronze.franchise_office__showing
UNION ALL SELECT 'bronze', 'franchise_office__unit', count(*) FROM real_estate.bronze.franchise_office__unit
UNION ALL SELECT 'staging', 'stg_property', count(*) FROM real_estate.staging.stg_property
UNION ALL SELECT 'staging', 'stg_agent', count(*) FROM real_estate.staging.stg_agent
UNION ALL SELECT 'staging', 'stg_viewing', count(*) FROM real_estate.staging.stg_viewing
UNION ALL SELECT 'gold', 'fact_viewing', count(*) FROM real_estate.gold.fact_viewing
UNION ALL SELECT 'gold', 'dim_property', count(*) FROM real_estate.gold.dim_property
UNION ALL SELECT 'gold', 'dim_agent', count(*) FROM real_estate.gold.dim_agent
UNION ALL SELECT 'gold', 'dim_office', count(*) FROM real_estate.gold.dim_office
UNION ALL SELECT 'gold', 'dim_date', count(*) FROM real_estate.gold.dim_date;