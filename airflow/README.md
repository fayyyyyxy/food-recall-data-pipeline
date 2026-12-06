# Local Airflow

The pipeline runs **extract → load Snowflake → dbt build and tests** every Monday
at 9 AM Chicago time. Airflow runs one pipeline at a time and
uses the latest schedule interval instead of creating a run for every past interval.

A manual run completed all three tasks successfully, and the deployed dashboard
showed the updated extraction time.

## Start

With Docker Desktop running and `dbt_env` active, run from the repository root:

```bash
python airflow/prepare_local.py
cd airflow
astro dev start
```

If your Terminal cannot find `astro`, use `/opt/homebrew/bin/astro` on this Mac.

Open the Airflow URL printed in Terminal. Find `food_recall_pipeline`, unpause it,
and trigger a manual run. All three tasks should turn green. The final task
builds the dbt tables and runs their tests.

## Local setup

`prepare_local.py` copies the Python scripts, dbt files, and pipeline credentials
into local folders under `include/`. Airflow reads these folders inside its
containers. Credentials stay out of Git and the Docker image. dbt has its own
Python environment inside the container to keep its packages separate from Airflow.

Run the helper again after changing scripts, dbt files, or credentials. Let an
Airflow run finish before running the loader or dbt separately, since both update
the same Snowflake tables.

## Refresh and stop

Each run downloads a full snapshot through the current UTC date, replaces the raw
Snowflake data, and rebuilds the dbt tables. After a successful run, click
**Refresh data** in the deployed dashboard to see the latest results.

For scheduled updates, keep your Mac awake with Docker and Airflow running. If a
task fails, check its logs and rerun after fixing the issue. A failed dbt build
may update only some tables; a successful rerun brings the tables up to date.

To stop Airflow while keeping its run history, run from this `airflow` folder:

```bash
astro dev stop
```
