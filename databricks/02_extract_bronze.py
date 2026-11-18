# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Extract: Supabase (both schemas) → bronze
# MAGIC Owner: Ahmed (S2) · Week 1, Task 2 (real tables) · Week 2, Task 4 (step log)
# MAGIC
# MAGIC Pulls all 8 operational tables over JDBC (session pooler) into `real_estate.bronze`,
# MAGIC unchanged plus 2 lineage columns, and appends row counts to `real_estate.bronze.etl_load_log`.
# MAGIC
# MAGIC **Week 2:** the same counts also go to `real_estate.staging.etl_step_log` as step `bronze_load`
# MAGIC (`docs/staging_contract.md` section 10), with the `run_id` the staging notebook uses too.
# MAGIC `etl_load_log` stays as it is (Week 1 history).
# MAGIC
# MAGIC **Result (30 Oct 2026, 03:25):** 8/8 tables match, `TOTAL source = 41 | bronze = 41`. Runtime 2 min 8 s.

# COMMAND ----------

# Extract: pull all 8 operational tables from Supabase into bronze and log row counts
import uuid

from pyspark.sql import functions as F

pw = dbutils.secrets.get("real_estate", "supabase_password")   # Databricks secret scope, never in code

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


def job_run_id():
    """The job's run ID when the job runs this notebook (task parameter run_id = {{job.run_id}}), else None.
    Reading a parameter that was not passed raises an error; it never creates a widget."""
    try:
        return dbutils.widgets.get("run_id") or None
    except Exception:
        return None


# One ID per pipeline run, shared with the staging task. Run by hand there is no job, so a new ID is made.
run_id = job_run_id() or f"manual-{uuid.uuid4()}"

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

# Step log: one bronze_load row per table (rows_in = Supabase rows, rows_out = bronze rows) in the run log
# shared with the staging notebook. Same table definition as in 02_staging (contract section 10).
spark.sql("""
    CREATE TABLE IF NOT EXISTS real_estate.staging.etl_step_log (
        run_id STRING NOT NULL, run_ts TIMESTAMP NOT NULL, step STRING NOT NULL, table_name STRING NOT NULL,
        rows_in BIGINT NOT NULL, rows_out BIGINT NOT NULL, note STRING)
""")
steps = spark.createDataFrame(
    [(tgt.removeprefix("real_estate."), n_src, n_bz, None if match else "source and bronze counts differ")
     for _, tgt, n_src, n_bz, match in results],
    "table_name string, rows_in bigint, rows_out bigint, note string")
# History is kept: a new run only adds rows. replaceWhere replaces nothing but this run's own bronze_load
# rows, so a repeated run of the same job run ID cannot log the same table twice.
(steps.select(F.lit(run_id).alias("run_id"), F.lit(run_at).alias("run_ts"), F.lit("bronze_load").alias("step"),
              "table_name", "rows_in", "rows_out", "note")
      .write.mode("overwrite")
      .option("replaceWhere", f"run_id = '{run_id}' AND step = 'bronze_load'")
      .saveAsTable("real_estate.staging.etl_step_log"))
print(f"run_id {run_id}: {len(results)} bronze_load rows written to staging.etl_step_log")
