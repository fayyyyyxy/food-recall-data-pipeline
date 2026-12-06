"""Download a snapshot of food recalls reported from 2020 onward."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


URL = "https://api.fda.gov/food/enforcement.json"
PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_DIR / "data" / "food_recalls_raw.json"


def main():
    records = []
    skip = 0
    total = None
    now = datetime.now(timezone.utc)
    extracted_at = now.isoformat()
    search = f"report_date:[20200101 TO {now:%Y%m%d}]"

    # Download up to 1,000 records per request.
    while total is None or skip < total:
        params = {
            "search": search,
            "limit": 1000,
            "skip": skip,
            "sort": "report_date:asc",
        }

        response = requests.get(URL, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()

        page_total = data["meta"]["results"]["total"]
        if total is None:
            total = page_total
            if total > 26000:
                raise RuntimeError("Too many records for skip/limit paging. Narrow the date range.")
        elif page_total != total:
            raise RuntimeError("The API total changed during extraction. Run the script again.")

        batch = data["results"]
        if not batch:
            raise RuntimeError("The API returned an empty page before extraction finished.")

        records.extend(batch)
        skip += len(batch)
        print(f"Downloaded {len(records)} / {total} records")

        if skip < total:
            time.sleep(1)

    # Keep the original records and source metadata without cleaning them.
    if len(records) != total:
        raise RuntimeError("Downloaded count does not match the API total.")

    output = {
        "source_url": URL,
        "search": search,
        "extracted_at_utc": extracted_at,
        "record_count": len(records),
        "meta": data["meta"],
        "results": records,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(output, file, indent=2, ensure_ascii=False)

    print(f"Saved {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
