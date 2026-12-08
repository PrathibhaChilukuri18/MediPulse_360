import pandas as pd
import json
import uuid

from pathlib import Path
from datetime import datetime, timezone, timedelta
from alert_database import get_connection

BASE = Path(__file__).resolve().parents[1]
SILVER = BASE / "data" / "silver"
ML = BASE / "data" / "gold" / "ml"

with open(BASE / "automation" / "alert_rules.json") as file:
    RULES = json.load(file)

created = 0
duplicates = 0


def create_alert(
    rule_name,
    entity_id,
    entity_name,
    severity,
    title,
    message,
    observed,
    threshold,
    source,
    is_test=0
):

    global created, duplicates

    rule = RULES[rule_name]

    if not rule["enabled"]:
        return

    now = datetime.now(timezone.utc)

    cutoff = now - timedelta(
        minutes=rule["cooldown_minutes"]
    )

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute("""
            SELECT alert_id
            FROM alerts
            WHERE rule_name = ?
            AND entity_id = ?
            AND is_test = ?
            AND severity = ?
            AND (
                status IN ('Open', 'Acknowledged')
                OR created_at >= ?
            )
            LIMIT 1
        """, (
            rule_name,
            entity_id,
            is_test,
            severity,
            cutoff.isoformat()
        )).fetchone()

        if existing:
            duplicates += 1
            connection.commit()
            return

        alert_id = str(uuid.uuid4())
        timestamp = now.isoformat()

        connection.execute("""
            INSERT INTO alerts (
                alert_id,
                rule_name,
                entity_id,
                entity_name,
                severity,
                title,
                message,
                observed_value,
                threshold_value,
                recipient_role,
                source,
                status,
                is_test,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?
            )
        """, (
            alert_id,
            rule_name,
            entity_id,
            entity_name,
            severity,
            title,
            message,
            float(observed),
            float(threshold),
            rule["recipient_role"],
            source,
            "Open",
            is_test,
            timestamp,
            timestamp
        ))

        connection.execute("""
            INSERT INTO alert_audit (
                alert_id,
                action,
                performed_by,
                previous_status,
                new_status,
                details,
                action_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            alert_id,
            "Created",
            "Alert Engine",
            None,
            "Open",
            message,
            timestamp
        ))

        connection.commit()

        created += 1

        print(f"[{severity}] {title}")
        print(f"  {message}")

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# RULE 1: BED OCCUPANCY

def check_bed_occupancy():

    print("\n1. CHECKING BED OCCUPANCY")

    rule = RULES["bed_occupancy"]

    beds = pd.read_csv(SILVER / "beds.csv")

    departments = pd.read_csv(
        SILVER / "departments.csv"
    )

    for department_id, group in beds.groupby(
        "department_id"
    ):

        total = len(group)

        occupied = (
            group["status"] == "Occupied"
        ).sum()

        occupancy = occupied / total * 100

        name = departments.loc[
            departments["department_id"] == department_id,
            "department_name"
        ].iloc[0]

        if occupancy >= rule["warning_threshold"]:

            critical = (
                occupancy >= rule["critical_threshold"]
            )

            threshold = (
                rule["critical_threshold"]
                if critical
                else rule["warning_threshold"]
            )

            create_alert(
                "bed_occupancy",
                department_id,
                name,
                "Critical" if critical else "Warning",
                "High bed occupancy",
                f"{name} occupancy is {occupancy:.2f}%.",
                occupancy,
                threshold,
                "Silver bed snapshot"
            )

    print("Bed occupancy check completed")


# RULE 2: EMERGENCY WAITING QUEUE

def check_emergency_queue():

    print("\n2. CHECKING EMERGENCY QUEUE")

    rule = RULES["emergency_queue"]

    visits = pd.read_csv(SILVER / "visits.csv")

    visits["arrival_time"] = pd.to_datetime(
        visits["arrival_time"],
        format="mixed",
        utc=True
    )

    visits["triage_time"] = pd.to_datetime(
        visits["triage_time"],
        format="mixed",
        utc=True
    )

    # Historical snapshot reference time

    reference = visits["arrival_time"].max()

    emergency = visits[
        visits["department_id"] == "D001"
    ].copy()

    waiting = emergency[
        (emergency["arrival_time"] <= reference) &
        (
            emergency["triage_time"].isna() |
            (emergency["triage_time"] > reference)
        )
    ].copy()

    waiting["waiting_minutes"] = (
        reference - waiting["arrival_time"]
    ).dt.total_seconds() / 60

    queue_size = len(waiting)

    overdue = waiting[
        waiting["waiting_minutes"] >=
        rule["waiting_threshold_minutes"]
    ]

    if queue_size >= rule["warning_queue_size"]:

        critical = (
            queue_size >= rule["critical_queue_size"]
        )

        threshold = (
            rule["critical_queue_size"]
            if critical
            else rule["warning_queue_size"]
        )

        create_alert(
            "emergency_queue",
            "D001",
            "Emergency",
            "Critical" if critical else "Warning",
            "Emergency queue pressure",
            f"Emergency queue contains {queue_size} patients.",
            queue_size,
            threshold,
            "Historical emergency snapshot"
        )

    for _, row in overdue.iterrows():

        create_alert(
            "emergency_queue",
            row["visit_id"],
            "Emergency visit",
            "Warning",
            "Emergency waiting threshold exceeded",
            f"Waiting time is {row['waiting_minutes']:.2f} minutes.",
            row["waiting_minutes"],
            rule["waiting_threshold_minutes"],
            "Historical emergency snapshot"
        )

    print("Waiting patients:", queue_size)
    print("Overdue patients:", len(overdue))
    print("Emergency queue check completed")


# RULE 3: CRITICAL MEDICINE STOCK

def check_critical_medicine():

    print("\n3. CHECKING CRITICAL MEDICINE STOCK")

    rule = RULES["critical_medicine"]

    pharmacy = pd.read_csv(SILVER / "pharmacy.csv")

    medicines = pd.read_csv(
        SILVER / "medicines.csv"
    )

    pharmacy["issued_at"] = pd.to_datetime(
        pharmacy["issued_at"],
        format="mixed"
    )

    latest = pharmacy.sort_values(
        ["issued_at", "prescription_id"]
    ).drop_duplicates(
        "medicine_id",
        keep="last"
    )

    latest = latest.merge(
        medicines,
        on="medicine_id",
        how="left"
    )

    critical_medicines = [
        "insulin",
        "heparin",
        "ceftriaxone"
    ]

    latest = latest[
        latest["medicine_name"].str.lower().isin(
            critical_medicines
        )
    ]

    for _, row in latest.iterrows():

        stock = row["stock_level"]
        reorder = row["reorder_level"]

        if stock <= reorder:

            critical = (
                stock <= rule["critical_stock_level"]
            )

            create_alert(
                "critical_medicine",
                row["medicine_id"],
                row["medicine_name"],
                "Critical" if critical else "Warning",
                "Critical medicine stock risk",
                f"{row['medicine_name']} stock is {stock} units.",
                stock,
                rule["critical_stock_level"]
                if critical else reorder,
                "Silver pharmacy snapshot"
            )

    print("Critical medicines checked:", len(latest))
    print("Medicine stock check completed")


# RULE 4: LABORATORY SLA

def check_laboratory_sla():

    print("\n4. CHECKING LABORATORY SLA")

    rule = RULES["laboratory_sla"]

    labs = pd.read_csv(SILVER / "labs.csv")

    labs["ordered_at"] = pd.to_datetime(
        labs["ordered_at"],
        format="mixed",
        utc=True
    )

    labs["completed_at"] = pd.to_datetime(
        labs["completed_at"],
        format="mixed",
        utc=True
    )

    reference = labs["ordered_at"].max()

    pending = labs[
        labs["completed_at"].isna() |
        (labs["completed_at"] > reference)
    ].copy()

    pending["elapsed_minutes"] = (
        reference - pending["ordered_at"]
    ).dt.total_seconds() / 60

    breached = pending[
        pending["elapsed_minutes"] >
        pending["sla_minutes"]
    ]

    for _, row in breached.iterrows():

        critical_threshold = (
            row["sla_minutes"] *
            rule["critical_sla_multiplier"]
        )

        critical = (
            row["elapsed_minutes"] >= critical_threshold
        )

        create_alert(
            "laboratory_sla",
            row["lab_id"],
            row["test_type"],
            "Critical" if critical else "Warning",
            "Laboratory SLA breached",
            (
                f"{row['test_type']} pending for "
                f"{row['elapsed_minutes']:.2f} minutes."
            ),
            row["elapsed_minutes"],
            critical_threshold
            if critical else row["sla_minutes"],
            "Historical laboratory snapshot"
        )

    print("Pending tests:", len(pending))
    print("Pending SLA breaches:", len(breached))
    print("Laboratory SLA check completed")


# RULE 5: PREDICTED DEPARTMENT OVERLOAD

def check_department_overload():

    print("\n5. CHECKING PREDICTED DEPARTMENT OVERLOAD")

    rule = RULES["department_overload"]

    forecast = pd.read_csv(
        ML / "department_overload_forecast.csv"
    )

    forecast = forecast[
        forecast["forecast_day"] <= rule["forecast_days"]
    ]

    for department_id, group in forecast.groupby(
        "department_id"
    ):

        row = group.loc[
            group["predicted_occupancy_percentage"].idxmax()
        ]

        occupancy = row["predicted_occupancy_percentage"]

        if occupancy >= rule["warning_threshold"]:

            critical = (
                occupancy >= rule["critical_threshold"]
            )

            threshold = (
                rule["critical_threshold"]
                if critical
                else rule["warning_threshold"]
            )

            create_alert(
                "department_overload",
                department_id,
                row["department_name"],
                "Critical" if critical else "Warning",
                "Predicted department overload",
                (
                    f"{row['department_name']} predicted "
                    f"occupancy is {occupancy:.2f}% on "
                    f"{row['forecast_date']}. "
                    "Review staffing and bed capacity."
                ),
                occupancy,
                threshold,
                "ML bed demand forecast"
            )

    print("Department overload check completed")


def main():

    print("=" * 60)
    print("MEDIPULSE 360 - AUTOMATED ALERT ENGINE")
    print("=" * 60)

    check_bed_occupancy()
    check_emergency_queue()
    check_critical_medicine()
    check_laboratory_sla()
    check_department_overload()

    connection = get_connection()

    summary = pd.read_sql_query("""
        SELECT severity, status, COUNT(*) AS total
        FROM alerts
        WHERE is_test = 0
        GROUP BY severity, status
    """, connection)

    audit_count = connection.execute(
        "SELECT COUNT(*) FROM alert_audit"
    ).fetchone()[0]

    connection.close()

    print("\n" + "=" * 60)
    print("ALERT ENGINE SUMMARY")
    print("=" * 60)

    print("Alert rules evaluated: 5")
    print("New alerts created:", created)
    print("Duplicate alerts prevented:", duplicates)
    print("Total audit records:", audit_count)

    print("\nALERT DISTRIBUTION")

    if summary.empty:
        print("No alerts generated")
    else:
        print(summary.to_string(index=False))

    print("=" * 60)
    print("ALERT ENGINE EXECUTION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()