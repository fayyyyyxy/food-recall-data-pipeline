"""Weekly food recall refresh using the project's existing Python and dbt code."""

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator


PROJECT = '/usr/local/airflow/include/runtime'
PYTHON = '/usr/local/airflow/pipeline_venv/bin/python'
DBT = '/usr/local/airflow/pipeline_venv/bin/dbt'

with DAG(
    dag_id='food_recall_pipeline',
    description='Extract openFDA records, load Snowflake, and build/test dbt models',
    start_date=pendulum.datetime(2026, 12, 1, tz='America/Chicago'),
    schedule='0 9 * * 1',  # Mondays at 9 AM Chicago time.
    catchup=False,
    max_active_runs=1,
    default_args={'owner': 'fay', 'retries': 1, 'retry_delay': timedelta(minutes=5)},
    tags=['food-recalls', 'mlds430'],
) as dag:
    extract = BashOperator(
        task_id='extract_food_recalls',
        bash_command=f'cd {PROJECT} && {PYTHON} src/extract_food_recalls.py',
    )
    load = BashOperator(
        task_id='load_snowflake',
        bash_command=f'cd {PROJECT} && {PYTHON} src/load_food_recalls.py',
    )
    build = BashOperator(
        task_id='build_and_test_dbt',
        bash_command=(
            f'cd {PROJECT} && {PYTHON} -m dotenv -f .env run -- '
            f'{DBT} build --project-dir dbt --profiles-dir dbt'
        ),
    )

    extract >> load >> build
