# Local Airflow

Uses the same Astro Runtime version as the class demo in a separate project.
The DAG runs **extract → load Snowflake → dbt build and tests**, weekly on
Monday at 9 AM America/Chicago. Catchup is disabled; only one run can be active.

Verified: a manual run completed all three tasks successfully in about 56 seconds.
The deployed dashboard then showed the refreshed extraction timestamp. The
manual run confirms the pipeline works; future scheduled execution still requires
the local environment to remain running.

## Start

With Docker Desktop running and `dbt_env` active, run from the repository root:

```bash
python airflow/prepare_local.py
cd airflow
astro dev start
```

If `astro` is not on your PATH on this Mac, use `/opt/homebrew/bin/astro` instead.

Open the Airflow URL printed by Astro. Find `food_recall_pipeline`, unpause it,
and trigger a manual run. Confirm all three tasks succeed. dbt's tests run in
the final task; a failure makes that task fail.

`prepare_local.py` copies existing project code and working pipeline credentials
into ignored folders under `include/`. These are mounted into the containers,
not copied into the Docker image. Private keys and `.env` are excluded from Git
and Docker builds. No credentials are written in the DAG. dbt runs in a separate
virtual environment inside the container to avoid dependency conflicts with Airflow.

Rerun the helper after editing Python scripts, dbt models, or credentials. Do not
run the standalone loader/dbt commands concurrently with the Airflow pipeline.

## Updates and stopping

Extraction uses the current UTC date and downloads a full snapshot. The loader
replaces the raw snapshot; dbt rebuilds the analytics tables. The deployed app
reads those same tables; use its Refresh data button after the DAG succeeds.
The app does not rerun the pipeline itself.

Scheduled runs require your Mac awake and Docker/Airflow running. This setup
is local orchestration, not an always-on cloud scheduler. A failed dbt build
can leave some analytics tables updated; fix the failure and rerun before
presenting the dashboard as fully refreshed.

```bash
# Run from this airflow folder; preserves local Airflow metadata.
astro dev stop
```
