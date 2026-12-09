import argparse
import json
import hashlib
from pathlib import Path

from google.cloud import bigquery
from google.api_core.exceptions import NotFound, BadRequest


PROJECT = "medipulse-360"

parser = argparse.ArgumentParser()
parser.add_argument("--backup", required=True)
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()

backup = Path(args.backup)

client = bigquery.Client(
    project=PROJECT,
    location="US"
)

manifest = json.loads(
    (backup / "manifest.json").read_text(encoding="utf-8")
)

missing_tables = []
missing_views = []
existing = 0

for item in manifest:

    folder = backup / item["dataset"]
    name = item["table"]

    metadata = json.loads(
        (folder / f"{name}.metadata.json").read_text(
            encoding="utf-8"
        )
    )

    original = bigquery.Table.from_api_repr(metadata)

    if original.project != PROJECT:
        raise RuntimeError("Incorrect backup project")

    if item["type"] == "TABLE":

        data_file = folder / f"{name}.jsonl"

        checksum = hashlib.sha256(
            data_file.read_bytes()
        ).hexdigest()

        if checksum != item["sha256"]:
            raise RuntimeError(f"Invalid checksum: {name}")

    table_id = f"{PROJECT}.{item['dataset']}.{name}"

    try:
        client.get_table(table_id)
        existing += 1

    except NotFound:

        if item["type"] == "TABLE":
            missing_tables.append((item, original))

        elif item["type"] == "VIEW":
            missing_views.append((item, original))

print("=" * 60)
print("MEDIPULSE 360 - WAREHOUSE RECOVERY")
print("=" * 60)
print("Backup objects:", len(manifest))
print("Existing objects:", existing)
print("Missing tables:", len(missing_tables))
print("Missing views:", len(missing_views))

if not args.apply:

    print("Backup checksums: PASSED")
    print("DRY RUN COMPLETED")
    print("No changes made to BigQuery")
    raise SystemExit(0)

# Ensure required datasets exist.

for name in sorted({item["dataset"] for item in manifest}):

    dataset_id = f"{PROJECT}.{name}"

    try:
        client.get_dataset(dataset_id)

    except NotFound:

        dataset = bigquery.Dataset(dataset_id)
        dataset.location = "US"

        client.create_dataset(dataset)

# Restore physical tables first.

restored = 0

for item, original in missing_tables:

    table_id = (
        f"{PROJECT}.{item['dataset']}.{item['table']}"
    )

    data_file = (
        backup
        / item["dataset"]
        / f"{item['table']}.jsonl"
    )

    config = bigquery.LoadJobConfig(
        schema=original.schema,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition=bigquery.WriteDisposition.WRITE_EMPTY,
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
        max_bad_records=0
    )

    if original.time_partitioning:
        config.time_partitioning = original.time_partitioning

    if original.range_partitioning:
        config.range_partitioning = original.range_partitioning

    if original.clustering_fields:
        config.clustering_fields = original.clustering_fields

    if item["rows"] == 0:

        table = bigquery.Table(
            table_id,
            schema=original.schema
        )

        table.time_partitioning = original.time_partitioning
        table.range_partitioning = original.range_partitioning
        table.clustering_fields = original.clustering_fields

        client.create_table(table)

    else:

        with data_file.open("rb") as file:

            job = client.load_table_from_file(
                file,
                table_id,
                job_config=config
            )

            job.result()

    actual = client.get_table(table_id).num_rows

    if actual != item["rows"]:
        raise RuntimeError(f"Row count mismatch: {table_id}")

    restored += 1
    print("RESTORED TABLE:", table_id)

# Restore views in dependency order.

pending = missing_views

while pending:

    remaining = []
    errors = []

    for item, original in pending:

        table_id = (
            f"{PROJECT}.{item['dataset']}.{item['table']}"
        )

        view = bigquery.Table(table_id)

        view.view_query = original.view_query
        view.view_use_legacy_sql = bool(
            original.view_use_legacy_sql
        )

        try:
            client.create_table(view)
            restored += 1
            print("RESTORED VIEW:", table_id)

        except (NotFound, BadRequest) as error:

            remaining.append((item, original))
            errors.append(str(error))

    if len(remaining) == len(pending):

        raise RuntimeError(
            "Unresolved view dependencies:\n"
            + "\n".join(errors)
        )

    pending = remaining

print("=" * 60)
print("WAREHOUSE RECOVERY COMPLETED")
print("Objects restored:", restored)
print("=" * 60)