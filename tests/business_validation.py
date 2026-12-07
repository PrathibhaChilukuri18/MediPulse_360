
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"

tables = {
    file.stem: pd.read_csv(file)
    for file in SILVER.glob("*.csv")
}

results = []


def check(table, rule, failures):
    failures = int(failures)

    results.append({
        "table": table,
        "rule": rule,
        "failed_records": failures,
        "status": "PASS" if failures == 0 else "FAIL"
    })


# 1. Primary key validation

primary_keys = {
    "patients": ["patient_id"],
    "appointments": ["appointment_id"],
    "visits": ["visit_id"],
    "beds": ["bed_id"],
    "labs": ["lab_id"],
    "pharmacy": ["prescription_id"],
    "staff": ["staff_id", "shift_start"],
    "emergency_events": ["event_id"],
    "departments": ["department_id"],
    "doctors": ["doctor_id"],
    "wards": ["ward_id"],
    "medicines": ["medicine_id"],
    "shifts": ["shift_id"]
}

for table, keys in primary_keys.items():

    df = tables[table]

    check(
        table,
        "Primary key uniqueness",
        df.duplicated(subset=keys).sum()
    )

    check(
        table,
        "Primary key missing values",
        df[keys].isna().any(axis=1).sum()
    )


# 2. Foreign key validation

relationships = [
    ("appointments", "patient_id", "patients"),
    ("appointments", "doctor_id", "doctors"),
    ("appointments", "department_id", "departments"),
    ("visits", "patient_id", "patients"),
    ("visits", "department_id", "departments"),
    ("beds", "ward_id", "wards"),
    ("labs", "visit_id", "visits"),
    ("pharmacy", "medicine_id", "medicines"),
    ("pharmacy", "visit_id", "visits"),
    ("staff", "department_id", "departments"),
    ("staff", "shift_id", "shifts"),
    ("doctors", "department_id", "departments"),
    ("wards", "department_id", "departments"),
    ("emergency_events", "visit_id", "visits")
]

for child, key, parent in relationships:

    invalid = ~tables[child][key].isin(
        tables[parent][key]
    )

    check(
        child,
        f"Foreign key: {key}",
        invalid.sum()
    )


# 3. Appointment validation

df = tables["appointments"]

completed = df["status"].eq("Completed")

check(
    "appointments",
    "Completed consultation timestamps",
    (
        completed &
        (
            df["consultation_start"].isna() |
            df["consultation_end"].isna()
        )
    ).sum()
)

check(
    "appointments",
    "Consultation time sequence",
    (
        pd.to_datetime(df["consultation_end"]) <
        pd.to_datetime(df["consultation_start"])
    ).sum()
)


# 4. Visit validation

df = tables["visits"]

check(
    "visits",
    "Triage after arrival",
    (
        pd.to_datetime(df["triage_time"]) <
        pd.to_datetime(df["arrival_time"])
    ).sum()
)

check(
    "visits",
    "Discharge after admission",
    (
        pd.to_datetime(df["discharge_time"]) <
        pd.to_datetime(df["admission_time"])
    ).sum()
)

check(
    "visits",
    "Inpatient admission time required",
    (
        df["visit_type"].eq("Inpatient") &
        df["admission_time"].isna()
    ).sum()
)

check(
    "visits",
    "Discharged patient requires discharge time",
    (
        df["status"].eq("Discharged") &
        df["discharge_time"].isna()
    ).sum()
)

check(
    "visits",
    "Active patient has no discharge time",
    (
        df["status"].eq("Active") &
        df["discharge_time"].notna()
    ).sum()
)


# 5. Bed validation

df = tables["beds"]

check(
    "beds",
    "Valid bed status",
    (~df["status"].isin([
        "Occupied", "Available", "Maintenance"
    ])).sum()
)

check(
    "beds",
    "Occupied bed requires timestamp",
    (
        df["status"].eq("Occupied") &
        df["occupied_since"].isna()
    ).sum()
)


# 6. Laboratory validation

df = tables["labs"]

check(
    "labs",
    "Completion after order time",
    (
        pd.to_datetime(df["completed_at"]) <
        pd.to_datetime(df["ordered_at"])
    ).sum()
)

check(
    "labs",
    "Completed test requires completion time",
    (
        df["result_status"].eq("Completed") &
        df["completed_at"].isna()
    ).sum()
)

check(
    "labs",
    "Positive SLA minutes",
    (df["sla_minutes"] <= 0).sum()
)


# 7. Pharmacy validation

df = tables["pharmacy"]

check(
    "pharmacy",
    "Non-negative stock level",
    (df["stock_level"] < 0).sum()
)

check(
    "pharmacy",
    "Positive medicine quantity",
    (df["quantity"] <= 0).sum()
)


# 8. Staff validation

df = tables["staff"]

check(
    "staff",
    "Shift end after shift start",
    (
        pd.to_datetime(df["shift_end"]) <=
        pd.to_datetime(df["shift_start"])
    ).sum()
)


# 9. Save quality report

report = pd.DataFrame(results)

report.to_csv(
    ROOT / "docs" / "business_validation_report.csv",
    index=False
)

passed = report["status"].eq("PASS").sum()
failed = report["status"].eq("FAIL").sum()

print("\nMEDIPULSE 360 - BUSINESS VALIDATION")
print("=" * 60)
print(report.to_string(index=False))
print("=" * 60)

print(f"Total checks: {len(report)}")
print(f"Passed checks: {passed}")
print(f"Failed checks: {failed}")

if failed == 0:
    print("ALL IMPLEMENTED BUSINESS CHECKS PASSED")
else:
    print("DATA QUALITY ISSUES FOUND")

print("Business validation report saved.")
