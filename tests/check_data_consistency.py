
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"

visits = pd.read_csv(SILVER / "visits.csv")
beds = pd.read_csv(SILVER / "beds.csv")
appointments = pd.read_csv(SILVER / "appointments.csv")
staff = pd.read_csv(SILVER / "staff.csv")
pharmacy = pd.read_csv(SILVER / "pharmacy.csv")

results = []


def check(rule, failures):

    failures = int(failures)

    results.append({
        "rule": rule,
        "failed_records": failures,
        "status": "PASS" if failures == 0 else "FAIL"
    })


# 1. Bed occupancy validation

active = visits[
    (visits["visit_type"] == "Inpatient") &
    (visits["status"] == "Active")
]

occupied = beds[
    beds["status"] == "Occupied"
]

check(
    "Bed occupancy count mismatch",
    abs(len(active) - len(occupied))
)

check(
    "Duplicate bed assignments",
    occupied["visit_id"].duplicated().sum()
)

check(
    "Missing occupied bed assignments",
    occupied["visit_id"].isna().sum()
)

check(
    "Invalid active visit assignments",
    (~occupied["visit_id"].isin(active["visit_id"])).sum()
)

check(
    "Active inpatients without beds",
    (~active["visit_id"].isin(occupied["visit_id"])).sum()
)

assigned = occupied.merge(
    active[["visit_id", "patient_id", "department_id"]],
    on="visit_id",
    suffixes=("_bed", "_visit")
)

check(
    "Incorrect bed department",
    (
        assigned["department_id_bed"] !=
        assigned["department_id_visit"]
    ).sum()
)

check(
    "Incorrect bed patient assignment",
    (
        assigned["patient_id_bed"] !=
        assigned["patient_id_visit"]
    ).sum()
)


# 2. Doctor appointment validation

completed = appointments[
    appointments["status"] == "Completed"
].copy()

completed["consultation_start"] = pd.to_datetime(
    completed["consultation_start"]
)

completed["consultation_end"] = pd.to_datetime(
    completed["consultation_end"]
)

completed = completed.sort_values(
    ["doctor_id", "consultation_start"]
)

completed["previous_end"] = (
    completed.groupby("doctor_id")["consultation_end"]
    .transform(lambda x: x.cummax().shift())
)

check(
    "Overlapping doctor appointments",
    (
        completed["consultation_start"] <
        completed["previous_end"]
    ).sum()
)


# 3. Staff shift validation

doctor_shifts = staff[
    staff["role"] == "Doctor"
].copy()

doctor_shifts["shift_start"] = pd.to_datetime(
    doctor_shifts["shift_start"]
)

doctor_shifts["shift_end"] = pd.to_datetime(
    doctor_shifts["shift_end"]
)

completed["shift_date"] = (
    completed["consultation_start"].dt.date
)

doctor_shifts["shift_date"] = (
    doctor_shifts["shift_start"].dt.date
)

schedule = completed.merge(
    doctor_shifts[
        ["staff_id", "shift_date", "shift_start", "shift_end"]
    ],
    left_on=["doctor_id", "shift_date"],
    right_on=["staff_id", "shift_date"],
    how="left"
)

check(
    "Appointments outside doctor shifts",
    (
        schedule["shift_start"].isna() |
        (
            schedule["consultation_start"] <
            schedule["shift_start"]
        ) |
        (
            schedule["consultation_end"] >
            schedule["shift_end"]
        )
    ).sum()
)


# 4. Pharmacy stock validation

pharmacy["issued_at"] = pd.to_datetime(
    pharmacy["issued_at"]
)

pharmacy = pharmacy.sort_values(
    ["medicine_id", "issued_at", "prescription_id"]
)

pharmacy["previous_stock"] = (
    pharmacy.groupby("medicine_id")["stock_level"]
    .shift()
)

check(
    "Incorrect opening stock",
    (
        pharmacy["previous_stock"].notna() &
        (
            pharmacy["opening_stock"] !=
            pharmacy["previous_stock"]
        )
    ).sum()
)

check(
    "Incorrect closing stock",
    (
        pharmacy["opening_stock"] +
        pharmacy["replenishment_quantity"] -
        pharmacy["quantity"] !=
        pharmacy["stock_level"]
    ).sum()
)

check(
    "Negative pharmacy stock",
    (pharmacy["stock_level"] < 0).sum()
)

check(
    "Negative replenishment quantity",
    (pharmacy["replenishment_quantity"] < 0).sum()
)


# 5. Save final validation report

report = pd.DataFrame(results)

report.to_csv(
    ROOT / "docs" / "final_consistency_report.csv",
    index=False
)

passed = report["status"].eq("PASS").sum()
failed = report["status"].eq("FAIL").sum()

print("\nMEDIPULSE 360 - FINAL CONSISTENCY VALIDATION")
print("=" * 65)

print(report.to_string(index=False))

print("=" * 65)
print(f"Total checks: {len(report)}")
print(f"Passed checks: {passed}")
print(f"Failed checks: {failed}")

if failed == 0:
    print("ALL CONSISTENCY CHECKS PASSED")
else:
    print("CONSISTENCY ISSUES REMAIN")

print("Final consistency report saved.")
