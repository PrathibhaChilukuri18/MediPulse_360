import json
import os

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count

spark = SparkSession.builder \
    .appName("MediPulse360LiveEventsExport") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

BASE = Path("/project")

STREAM_DIR = BASE / "data" / "streaming" / "silver"

OUTPUT_DIR = BASE / "data" / "streaming" / "api"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("MEDIPULSE 360 - LIVE EVENTS EXPORT")
print("=" * 60)

events = spark.read.parquet(str(STREAM_DIR))

events = events.filter(
    col("source") == "medipulse_simulator"
)

events = events.dropDuplicates(["event_id"])

total_events = events.count()

topic_counts = events.groupBy("topic").agg(
    count("*").alias("total_events")
).collect()

latest_events = events.orderBy(
    col("event_timestamp").desc(),
    col("topic"),
    col("partition"),
    col("offset").desc()
).limit(500)

records = [
    json.loads(row)
    for row in latest_events.toJSON().collect()
]

output = {
    "status": "success",
    "data_mode": "streaming_snapshot",
    "summary": {
        "total_events": total_events,
        "returned_events": len(records),
        "emergency_arrivals": 0,
        "admissions": 0,
        "discharges": 0,
        "bed_status_changes": 0
    },
    "events": records,
    "source": "Kafka and PySpark Silver Stream",
    "exported_at": datetime.now(
        timezone.utc
    ).isoformat()
}

for row in topic_counts:

    output["summary"][row["topic"]] = (
        row["total_events"]
    )

output_path = OUTPUT_DIR / "live_events.json"
temp_path = OUTPUT_DIR / "live_events.tmp"

with open(temp_path, "w", encoding="utf-8") as file:

    json.dump(output, file, indent=4)

os.replace(temp_path, output_path)

print("\nSTREAMING EVENT SUMMARY")

for key, value in output["summary"].items():

    print(f"{key}: {value}")

print("\nOutput:", output_path)

spark.stop()

print("=" * 60)
print("LIVE EVENTS EXPORT COMPLETED")
print("=" * 60)