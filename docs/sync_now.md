# Sync now test build (Week 1)

## What it does
When you click the button, it triggers a Databricks job that adds the current time to the log table. Once the job finishes, the page reads the latest timestamp again and shows the old time, new time, and how long the whole process took.
## How it works
The page keeps checking because the run-now request only tells it that the job started, not whether it finished successfully. So it asks Databricks for the job status every few seconds, waits until it succeeds, then shows the updated time and stops after 180 seconds if the job takes too long.

## Results
- Job duration in Databricks: 13 s
- Click-to-done time on the page: 14 s
- Before: 2026-10-31T15:50:26Z, After: 2026-10-31T16:04:56Z

## Things to know
- Databricks times are UTC; Bahrain is UTC+3
- Free Edition: one 2XS warehouse and a daily compute quota, so do not run the job in a loop
- Token and settings live only in .streamlit/secrets.toml (git-ignored); token expires about 28 Feb 2027 (120 days)