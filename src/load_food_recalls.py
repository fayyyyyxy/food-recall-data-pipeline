"""Load the downloaded food recall snapshot into Snowflake."""

import json
import os
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_PATH = PROJECT_DIR / "data" / "food_recalls_raw.json"


def main():
    # Read the snapshot and check it before changing any Snowflake data.
    with INPUT_PATH.open(encoding="utf-8") as file:
        data = json.load(file)

    records = data["results"]
    extracted_at = data["extracted_at_utc"]
    if not records or len(records) != data["record_count"]:
        raise ValueError("The snapshot is empty or its record count is incorrect.")

    load_dotenv(PROJECT_DIR / ".env")
    connection = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        private_key_file_pwd=os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE") or None,
        login_timeout=20,
    )
    cursor = connection.cursor()

    try:
        # Use an explicit destination so class tables cannot be affected.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS FOOD_RECALL_DB.RAW.FOOD_RECALLS (
                RAW_RECORD VARIANT,
                EXTRACTED_AT TIMESTAMP_TZ
            )
        """)

        # Replace the snapshot atomically. A failed load restores the old rows.
        cursor.execute("BEGIN")
        cursor.execute("DELETE FROM FOOD_RECALL_DB.RAW.FOOD_RECALLS")

        for start in range(0, len(records), 1000):
            batch = records[start:start + 1000]
            cursor.execute(
                """
                INSERT INTO FOOD_RECALL_DB.RAW.FOOD_RECALLS
                    (RAW_RECORD, EXTRACTED_AT)
                SELECT VALUE, TO_TIMESTAMP_TZ(%s)
                FROM TABLE(FLATTEN(INPUT => PARSE_JSON(%s)))
                """,
                (extracted_at, json.dumps(batch)),
            )
            print(f"Loaded {min(start + 1000, len(records))} / {len(records)} records")

        cursor.execute("SELECT COUNT(*) FROM FOOD_RECALL_DB.RAW.FOOD_RECALLS")
        loaded_count = cursor.fetchone()[0]
        if loaded_count != len(records):
            raise RuntimeError("Snowflake row count does not match the snapshot.")

        connection.commit()
        print(f"Verified: {loaded_count} rows in FOOD_RECALL_DB.RAW.FOOD_RECALLS")
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
