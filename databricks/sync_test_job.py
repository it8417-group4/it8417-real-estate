# Databricks notebook source
# MAGIC %md
# MAGIC # Sync now test job (S3, Week 1)
# MAGIC Writes the current time to `real_estate.gold.sync_test_log`. The Warehouse page
# MAGIC (`app/pages/3_Warehouse.py`) reads `max(run_time)` before and after triggering this job
# MAGIC through the Jobs API, so a changed time proves the button really ran the job.
# MAGIC In Week 3 this job is replaced by the real bronze → staging → gold pipeline.

# COMMAND ----------

# The table is created on the first run; later runs only append one row.
spark.sql("""
    CREATE TABLE IF NOT EXISTS real_estate.gold.sync_test_log (
        run_time TIMESTAMP
    )
""")

# COMMAND ----------

spark.sql("INSERT INTO real_estate.gold.sync_test_log VALUES (current_timestamp())")
display(spark.sql("SELECT max(run_time) AS last_run FROM real_estate.gold.sync_test_log"))
