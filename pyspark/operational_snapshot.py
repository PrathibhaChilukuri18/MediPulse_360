import csv
import json

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import Window
from pyspark.sql.functions import col, row_number, max as spark_max


ROOT = Path("/project")

STATE_FILE = (
    ROOT / "data" / "streaming" /
    "state" / "operational_state.json"
)

BEDS_FILE = ROOT / "data" / "silver" / "beds.csv"


def build_operational_snapshot(events):

    if not STATE_FILE.exists():

        return {
            "status": "waiting",
            "message": "Operational simulator not started"
        }

    with open(STATE_FILE, encoding="utf-8") as file:
        session = json.load(file)

    session_id = session["session_id"]

    now = datetime.now(timezone.utc)

    operational = events.filter(
        col("event_id").startswith(
            f"OPS-{session_id}-"
        )
    ).dropDuplicates(["event_id"])

    with open(
        BEDS_FILE,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        beds = {
            bed["bed_id"]: bed
            for bed in csv.DictReader(file)
        }

    # Find the latest status of every bed.

    bed_window = Window.partitionBy(
        "bed_id"
    ).orderBy(
        col("event_timestamp").desc(),
        col("partition").desc(),
        col("offset").desc()
    )

    latest_bed_events = (
        operational
        .filter(
            col("event_type") == "bed_status_change"
        )
        .withColumn(
            "row_number",
            row_number().over(bed_window)
        )
        .filter(col("row_number") == 1)
        .drop("row_number")
    )

    bed_changes = [
        json.loads(row)
        for row in latest_bed_events.toJSON().collect()
    ]

    for event in bed_changes:

        bed_id = event["bed_id"]

        if bed_id not in beds:
            continue

        bed = beds[bed_id]

        if bed["status"] == "Maintenance":
            continue

        bed["status"] = event["status"]

        if event["status"] == "Occupied":

            bed["patient_id"] = event["patient_id"]
            bed["visit_id"] = event["visit_id"]

            bed["occupied_since"] = (
                event["event_timestamp"]
            )

            bed["released_at"] = ""

        elif event["status"] == "Available":

            bed["patient_id"] = ""
            bed["visit_id"] = ""
            bed["occupied_since"] = ""

            bed["released_at"] = (
                event["event_timestamp"]
            )

    # Identify emergency patients still waiting.

    arrivals = operational.filter(
        col("event_type") == "emergency_arrival"
    )

    admitted = (
        operational
        .filter(col("event_type") == "admission")
        .select("visit_id")
        .distinct()
    )

    waiting = arrivals.join(
        admitted,
        on="visit_id",
        how="left_anti"
    )

    waiting_patients = [
        json.loads(row)
        for row in waiting.toJSON().collect()
    ]

    overdue_patients = 0

    for patient in waiting_patients:

        arrival_time = datetime.fromisoformat(
            patient["event_timestamp"].replace(
                "Z", "+00:00"
            )
        )

        if arrival_time.tzinfo is None:
            arrival_time = arrival_time.replace(
                tzinfo=timezone.utc
            )

        waiting_minutes = max(
            0,
            (now - arrival_time).total_seconds() / 60
        )

        patient["waiting_minutes"] = round(
            waiting_minutes, 2
        )

        if waiting_minutes > 30:
            overdue_patients += 1

    waiting_patients.sort(
        key=lambda patient: patient["waiting_minutes"],
        reverse=True
    )

    bed_records = list(beds.values())

    total = len(bed_records)

    occupied = sum(
        bed["status"] == "Occupied"
        for bed in bed_records
    )

    available = sum(
        bed["status"] == "Available"
        for bed in bed_records
    )

    maintenance = sum(
        bed["status"] == "Maintenance"
        for bed in bed_records
    )

    latest = operational.agg(
        spark_max("event_timestamp").alias("latest")
    ).first()["latest"]

    latest_event_at = (
        latest.replace(tzinfo=timezone.utc).isoformat()
        if latest is not None
        else None
    )

    return {
        "status": "success",
        "session_id": session_id,
        "started_at": session["started_at"],
        "updated_at": now.isoformat(),
        "latest_event_at": latest_event_at,

        "bed_summary": {
            "total_beds": total,
            "occupied_beds": occupied,
            "available_beds": available,
            "maintenance_beds": maintenance,
            "occupancy_rate": round(
                occupied / total * 100, 2
            ) if total else 0
        },

        "emergency_summary": {
            "waiting_patients": len(waiting_patients),
            "overdue_patients": overdue_patients,
            "average_waiting_minutes": round(
                sum(
                    patient["waiting_minutes"]
                    for patient in waiting_patients
                ) / len(waiting_patients), 2
            ) if waiting_patients else 0
        },

        "beds": bed_records,
        "waiting_patients": waiting_patients
    }