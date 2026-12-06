FROM astrocrpublic.azurecr.io/runtime:3.4-1

# Isolate pipeline/dbt dependencies from Airflow's own packages.
RUN python -m venv /usr/local/airflow/pipeline_venv && \
    /usr/local/airflow/pipeline_venv/bin/pip install --no-cache-dir \
    'requests>=2.32,<3' 'python-dotenv[cli]>=1,<2' \
    'dbt-core>=1.10,<2' 'dbt-snowflake>=1.10,<2'
