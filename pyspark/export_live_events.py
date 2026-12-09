from operational_snapshot import build_operational_snapshot
import json
import os
import time

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count
from pyspark import StorageLevel

spark = SparkSession.builder \
    .appName("MediPulse360LiveEventsExport") \
    .config("spark.sql.session.timeZone", "UTC") \
    .config("spark.sql.shuffle.partitions", "4") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

BASE = Path("/project")

STREAM_DIR = BASE / "data" / "streaming" / "silver"

OUTPUT_DIR = BASE / "data" / "streaming" / "api"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REFRESH_SECONDS = 10


def export_live_events():

    events = spark.read.parquet(str(STREAM_DIR))

    events = events.filter(
        col("source") == "medipulse_simulator"
    ).dropDuplicates(["event_id"])

    events.persist(StorageLevel.MEMORY_AND_DISK)

    try:

        topic_counts = events.groupBy("topic").agg(
            count("*").alias("total_events")
        ).collect()

        total_events = sum(
            row["total_events"]
            for row in topic_counts
        )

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

        with open(
            temp_path, "w", encoding="utf-8"
        ) as file:

            output["operational"] = build_operational_snapshot(events)
            json.dump(output, file, indent=4)

        os.replace(temp_path, output_path)

        print("\n" + "=" * 60)

        print("LIVE EVENTS UPDATED")

        print("Updated at:", output["exported_at"])

        for key, value in output["summary"].items():

            print(f"{key}: {value}")

        print("=" * 60, flush=True)

    finally:

        events.unpersist()


print("=" * 60)
print("MEDIPULSE 360 - CONTINUOUS LIVE EXPORT")
print("Refresh interval: 10 seconds")
print("=" * 60)

try:

    while True:

        try:

            export_live_events()

        except Exception as error:

            print(
                f"Export failed. Retrying: {error}",
                flush=True
            )

        time.sleep(REFRESH_SECONDS)

except KeyboardInterrupt:

    print("\nLive export stopped.")

finally:

    spark.stop()