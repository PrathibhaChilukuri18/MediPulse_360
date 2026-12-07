
import csv
import time
import pandas as pd
from pathlib import Path
from google.cloud import bigquery
from google.api_core.exceptions import NotFound

# Project configuration

PROJECT_ID = "medipulse-360"
LOCATION = "US"

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOCS = ROOT / "docs"

client = bigquery.Client(
    project=PROJECT_ID,
    location=LOCATION
)

results = []

# Count CSV records excluding the header

def count_csv_rows(file_path):

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.reader(file)
        next(reader, None)

        return sum(1 for row in reader if row)


# Upload Bronze and Silver datasets

for layer in ["bronze", "silver"]:

    folder = DATA / layer
    files = sorted(folder.glob("*.csv"))

    print("\n" + "=" * 60)
    print(f"UPLOADING {layer.upper()} DATASET")
    print(f"CSV files found: {len(files)}")
    print("=" * 60)

    for file_path in files:

        table_name = file_path.stem

        table_id = (
            f"{PROJECT_ID}.{layer}.{table_name}"
        )

        local_rows = count_csv_rows(file_path)
        cloud_rows = None

        try:

            # Check whether the table already exists

            try:

                existing = client.get_table(table_id)

            except NotFound:

                existing = None

            if existing is not None:

                cloud_rows = existing.num_rows

                if cloud_rows == local_rows:

                    status = "SKIPPED"

                    print(
                        f"{table_name}: SKIPPED "
                        f"({cloud_rows} rows already present)"
                    )

                else:

                    status = "COUNT_MISMATCH"

                    print(
                        f"{table_name}: COUNT MISMATCH "
                        f"Local={local_rows}, "
                        f"BigQuery={cloud_rows}"
                    )

            else:

                # Configure CSV upload

                job_config = bigquery.LoadJobConfig(
                    source_format=bigquery.SourceFormat.CSV,
                    skip_leading_rows=1,
                    autodetect=True,
                    write_disposition=(
                        bigquery.WriteDisposition.WRITE_EMPTY
                    ),
                    max_bad_records=0,
                    allow_quoted_newlines=True
                )

                # Upload file

                with open(file_path, "rb") as source:

                    job = client.load_table_from_file(
                        source,
                        table_id,
                        job_config=job_config,
                        location=LOCATION
                    )

                job.result()

                # Verify uploaded records

                table = client.get_table(table_id)
                cloud_rows = table.num_rows

                if cloud_rows == local_rows:

                    status = "SUCCESS"

                else:

                    status = "COUNT_MISMATCH"

                print(
                    f"{table_name}: {status} "
                    f"({cloud_rows} rows)"
                )

                time.sleep(1)

            results.append({
                "dataset": layer,
                "table": table_name,
                "local_rows": local_rows,
                "bigquery_rows": cloud_rows,
                "status": status,
                "error": ""
            })

        except Exception as error:

            print(f"{table_name}: FAILED")
            print(str(error))

            results.append({
                "dataset": layer,
                "table": table_name,
                "local_rows": local_rows,
                "bigquery_rows": cloud_rows,
                "status": "FAILED",
                "error": str(error)
            })


# Generate upload report

report = pd.DataFrame(results)

DOCS.mkdir(parents=True, exist_ok=True)

report.to_csv(
    DOCS / "bigquery_upload_report.csv",
    index=False
)

successful = report["status"].eq("SUCCESS").sum()
skipped = report["status"].eq("SKIPPED").sum()
failed = report["status"].eq("FAILED").sum()
mismatched = report["status"].eq("COUNT_MISMATCH").sum()

print("\n" + "=" * 60)
print("MEDIPULSE 360 - BIGQUERY UPLOAD SUMMARY")
print("=" * 60)

print(f"Total tables processed: {len(report)}")
print(f"Successfully uploaded: {successful}")
print(f"Already existing: {skipped}")
print(f"Failed uploads: {failed}")
print(f"Row count mismatches: {mismatched}")

print("\nReport saved:")
print("docs/bigquery_upload_report.csv")

if failed == 0 and mismatched == 0:

    print("\nALL TABLES VERIFIED SUCCESSFULLY")

else:

    print("\nSOME TABLES REQUIRE ATTENTION")

print("=" * 60)
