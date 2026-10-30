# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Extract: Supabase (both schemas) → bronze
# MAGIC Owner: Ahmed (S2) · Week 1, Task 2 (real tables)
# MAGIC
# MAGIC Pulls all 8 operational tables over JDBC (session pooler) into `real_estate.bronze`,
# MAGIC unchanged plus 2 lineage columns, and appends row counts to `real_estate.bronze.etl_load_log`.
# MAGIC
# MAGIC **Result (30 Oct 2026, 03:25):** 8/8 tables match, `TOTAL source = 41 | bronze = 41`. Runtime 2 min 8 s.

# COMMAND ----------

# One-time input box for the Supabase DB password (from the group vault). Removed in the last cell.
dbutils.widgets.text("pg_password", "", "Supabase DB password (one-time)")

# COMMAND ----------

# Extract: pull all 8 operational tables from Supabase into bronze and log row counts
from pyspark.sql import functions as F

pw = dbutils.widgets.get("pg_password")
assert pw, "Type the password in the box at the top first"

PG_HOST, PG_PORT = "aws-0-eu-north-1.pooler.supabase.com", 5432
JDBC_OPTS = {
    "url": f"jdbc:postgresql://{PG_HOST}:{PG_PORT}/postgres?sslmode=require",
    "driver": "org.postgresql.Driver",
    "user": "postgres.wydljapyvksttaylmzfj",   # session pooler user = postgres.<project-ref>
    "password": pw,
}
TABLES = [
    "agency_listings.agent", "agency_listings.property",
    "agency_listings.listing", "agency_listings.viewing",
    "franchise_office.realtor", "franchise_office.unit",
    "franchise_office.prospect", "franchise_office.showing",
]
run_at = spark.sql("SELECT current_timestamp() AS t").first()["t"]  # one timestamp for the whole run

def land(src):
    """Read one source table, write it raw to bronze (+2 lineage columns), return both counts."""
    df = spark.read.format("jdbc").options(**JDBC_OPTS).option("dbtable", src).load()
    n_src = df.count()
    tgt = "real_estate.bronze." + src.replace(".", "__")   # e.g. bronze.agency_listings__agent
    (df.withColumn("_source", F.lit("supabase." + src))
       .withColumn("_ingested_at", F.current_timestamp())
       .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(tgt))
    n_bz = spark.table(tgt).count()
    return (src, tgt, n_src, n_bz, n_src == n_bz)

results = [land(t) for t in TABLES]

log = (spark.createDataFrame(results, "source_table string, target_table string, "
                             "source_rows long, bronze_rows long, match boolean")
       .withColumn("step", F.lit("extract_to_bronze"))
       .withColumn("run_at", F.lit(run_at)))
log.write.mode("append").saveAsTable("real_estate.bronze.etl_load_log")
display(log)
print("TOTAL source =", sum(r[2] for r in results), "| bronze =", sum(r[3] for r in results),
      "| all match =", all(r[4] for r in results))
# Result: TOTAL source = 41 | bronze = 41 | all match = True
# agent 5, property 5, listing 5, viewing 6, realtor 5, unit 5, prospect 5, showing 5

# COMMAND ----------

# Clean up: remove the password box so the password is not kept in the notebook
dbutils.widgets.remove("pg_password")
print("password box removed")
