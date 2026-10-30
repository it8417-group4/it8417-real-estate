# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Pull spike: can Databricks read Supabase directly?
# MAGIC Owner: Ahmed (S2) · Week 1, Task 2 · Time-box: 1 hour (used ~20 min)
# MAGIC
# MAGIC **Question:** Can Databricks Free Edition (serverless) read a Supabase table over JDBC
# MAGIC through the session pooler ("pull"), or do we need "push" (Python → Parquet → volume)?
# MAGIC
# MAGIC **Result (30 Oct 2026):** TCP to the pooler is OPEN, JDBC read works, `source=5 bronze=5 match=True`.
# MAGIC Pull is chosen. See `docs/data_path.md`.

# COMMAND ----------

# Step 1 · Network test. Free Edition restricts outbound internet, so check the pooler
# is reachable before trying JDBC. No password is sent here.
import socket

PG_HOST = "aws-0-eu-north-1.pooler.supabase.com"  # Supabase session pooler (IPv4)
PG_PORT = 5432

def can_reach(host, port, timeout=5):
    """Try to open a TCP connection. No password is sent."""
    try:
        ip = socket.gethostbyname(host)
    except Exception as e:
        return f"DNS FAILED for {host}: {e}"
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return f"OPEN: {host} ({ip}):{port}"
    except Exception as e:
        return f"BLOCKED: {host} ({ip}):{port} -> {type(e).__name__}: {e}"

print(can_reach(PG_HOST, PG_PORT))
# Result: OPEN: aws-0-eu-north-1.pooler.supabase.com (16.16.102.12):5432

# COMMAND ----------

# Step 2 · One-time input box for the Supabase DB password (typed by a team member,
# taken from the group vault). It is removed again in step 4.
dbutils.widgets.text("pg_password", "", "Supabase DB password (one-time)")

# COMMAND ----------

# Step 3 · Pull: read Supabase over JDBC (session pooler) and land it in bronze
from pyspark.sql import functions as F

pw = dbutils.widgets.get("pg_password")
assert pw, "Type the password in the box at the top first"

JDBC_URL = f"jdbc:postgresql://{PG_HOST}:{PG_PORT}/postgres?sslmode=require"
PG_USER = "postgres.wydljapyvksttaylmzfj"   # session pooler user = postgres.<project-ref>
SOURCE = "s2_scratch.test_property"          # scratch table (5 rows) until S1's tables exist
TARGET = "real_estate.bronze.test_property"

reader = (spark.read.format("jdbc")
          .option("url", JDBC_URL)
          .option("driver", "org.postgresql.Driver")
          .option("dbtable", SOURCE)
          .option("user", PG_USER)
          .option("password", pw))
df = reader.load()
source_count = df.count()

# Bronze = raw copy + 2 lineage columns (where it came from, when it was loaded)
(df.withColumn("_source", F.lit(f"supabase.{SOURCE}"))
   .withColumn("_ingested_at", F.current_timestamp())
   .write.mode("overwrite").saveAsTable(TARGET))

bronze_count = spark.table(TARGET).count()
print(f"source={source_count} bronze={bronze_count} match={source_count == bronze_count}")
# Result: source=5 bronze=5 match=True  (~42 s on the serverless 2X-Small)

# COMMAND ----------

# Step 4 · Clean up: remove the password box so the password is not kept in the notebook
dbutils.widgets.remove("pg_password")
print("password box removed")
