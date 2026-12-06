# Food Recall Data Pipeline

MLDS 430 final project exploring FDA food recall trends, reasons, classifications, and reported distribution.

**Pipeline:** openFDA API → Python → Snowflake raw JSON → dbt tables and tests → Streamlit.

## Data and dashboard

The extraction selects records with `report_date` from **January 1, 2020 through the current UTC date**. The initial snapshot was extracted on December 5, 2026. The initial snapshot contains 10,496 records; one missing a recall number is retained in staging but excluded from analytics. FDA can revise historical records, so future extractions may differ.

The dashboard includes year/classification/reason filters, product-record and distinct-event counts, monthly trends, reason and classification charts, and a distribution-state map. The record explorer combines keyword search with a state or distribution-group filter, including nationwide records. Choose **All records** to remove the geographic restriction; sidebar filters still apply. Click any table cell to view the full record details.

**Dashboard overview**

![Food Recall Patterns dashboard with filters, headline metrics, and recall trend](docs/images/dashboard_overview.png)

**Reported distribution by state**

![Reported distribution map with nationwide and uncertain records counted separately](docs/images/dashboard_distribution.png)

## Setup

Run commands from the repository root. Tested locally with Python 3.14 and Snowflake key-pair authentication. You need a Snowflake account, warehouse, and permission to create the project objects.

```bash
python -m pip install -r requirements.txt
cp .env.example .env
cp dbt/profiles.yml.example dbt/profiles.yml
```

Fill in `.env` with your Snowflake settings and the absolute path to your private key. Keep the key outside the repository. `.env` and `profiles.yml` are ignored by Git; example files contain placeholders only.

Create these objects in Snowflake using a role with the required permissions:

```sql
CREATE DATABASE IF NOT EXISTS FOOD_RECALL_DB;
CREATE SCHEMA IF NOT EXISTS FOOD_RECALL_DB.RAW;
CREATE SCHEMA IF NOT EXISTS FOOD_RECALL_DB.ANALYTICS;
```

## Run

```bash
# Extract the snapshot and load it into Snowflake.
python src/extract_food_recalls.py
python src/load_food_recalls.py

# Check the connection, then build tables and run tests.
python -m dotenv -f .env run -- dbt debug --project-dir dbt --profiles-dir dbt
python -m dotenv -f .env run -- dbt build --project-dir dbt --profiles-dir dbt

# Open the dashboard.
python -m streamlit run app/streamlit_app.py
```

The loader replaces `FOOD_RECALL_DB.RAW.FOOD_RECALLS` within a transaction and verifies its row count. Repeated loads do not accumulate snapshots. The app reads Snowflake tables, caches results for ten minutes, and provides a **Refresh data** button. It does not rerun the pipeline.

## dbt models

All models are materialized as tables in `FOOD_RECALL_DB.ANALYTICS`.

| Model | Purpose |
|---|---|
| `stg_food_recalls` | Extract JSON fields, type dates, trim text, and flag missing recall numbers |
| `fct_food_recalls` | One row per identified product recall, with keyword-based reason categories |
| `monthly_recall_summary` | Product recall counts by report month, reason category, and classification |
| `int_recall_distribution` | Assign a distribution group and extract eligible state mentions |
| `bridge_recall_states` | One row per eligible recall/state pair |

Tests check required fields, unique keys, accepted values, relationships, count reconciliation, and distribution eligibility. A unit test covers exclusions, nationwide wording, mixed-country lists, and ambiguous abbreviations.

## Interpretation

- Product recall records and recall events are different; one event can include several products.
- Trends use **report date**, not initiation date. The latest year and month are incomplete.
- Reason categories are project-defined heuristics, separate from FDA classifications. See [reason rules and FDA references](docs/reason_categories.md).
- The map shows explicit distribution-state mentions, not firm locations or complete product coverage. Nationwide, uncertain, and unavailable descriptions are counted separately. A recall can count in several states; do not add state counts to calculate unique recalls. See [distribution rules](docs/distribution_rules.md).
- This is historical analysis, not a live safety-alert service. Published recall status is not suitable for measuring recall resolution time.

## Project files

`src/` contains extraction/loading scripts; `dbt/` contains models and tests; `app/` contains the dashboard; `docs/` explains text rules; `.streamlit/` contains the theme. Downloaded snapshots in `data/` are ignored by Git.

## Deployment preparation

The app supports Streamlit Cloud secrets under `[snowflake]`; see the placeholder
[secrets template](.streamlit/secrets.toml.example). Use the dedicated read-only
dashboard user and its key. Enter real values in Cloud **Advanced settings → Secrets**,
never in GitHub. The local app still uses `.env` when no Snowflake secrets section exists.
Deploy from the repository root with entry point `app/streamlit_app.py`; dependencies
are in `requirements.txt`. The deployed dashboard is available at [food-recall-patterns.streamlit.app](https://food-recall-patterns.streamlit.app/).

Optional local Airflow orchestration is configured in `airflow/`; see the [Airflow setup](airflow/README.md). A manual run completed all three tasks successfully, and the deployed dashboard displayed the new extraction timestamp after Refresh data.

## Sources

- [openFDA Food Enforcement API documentation](https://open.fda.gov/apis/food/enforcement/how-to-use-the-endpoint/)
