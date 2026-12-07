
import pandas as pd
import random
from pathlib import Path

random.seed(42)

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"

visits = pd.read_csv(SILVER / "visits.csv")
beds = pd.read_csv(SILVER / "beds.csv")
wards = pd.read_csv(SILVER / "wards.csv")
appointments = pd.read_csv(SILVER / "appointments.csv")
staff = pd.read_csv(SILVER / "staff.csv")
pharmacy = pd.read_csv(SILVER / "pharmacy.csv")
medicines = pd.read_csv(SILVER / "medicines.csv")

processed_at = pd.Timestamp.now(tz="UTC")

# 1. CORRECT BED OCCUPANCY

active = visits[
    (visits["visit_type"] == "Inpatient") &
    (visits["status"] == "Active")
].copy()

beds = beds.merge(
    wards[["ward_id", "department_id"]],
    on="ward_id",
    how="left"
)

beds["visit_id"] = pd.NA
beds["patient_id"] = pd.NA
beds["occupied_since"] = beds["occupied_since"].astype(object)
beds["released_at"] = beds["released_at"].astype(object)

beds.loc[
    beds["status"] != "Maintenance", "status"
] = "Available"

beds["occupied_since"] = pd.NA
beds["released_at"] = pd.NA

assigned = 0

for _, patient in active.iterrows():

    available = beds[
        (beds["department_id"] == patient["department_id"]) &
        (beds["status"] == "Available")
    ]

    if available.empty:
        raise ValueError(
            "Insufficient beds for active inpatients"
        )

    index = available.index[0]

    beds.loc[index, "status"] = "Occupied"
    beds.loc[index, "visit_id"] = patient["visit_id"]
    beds.loc[index, "patient_id"] = patient["patient_id"]
    beds.loc[index, "occupied_since"] = patient["admission_time"]

    assigned += 1

beds["processed_at"] = processed_at

print("\n1. BED OCCUPANCY CORRECTED")
print(f"Active inpatients: {len(active)}")
print(f"Occupied beds: {assigned}")


# 2. CORRECT DOCTOR APPOINTMENTS

date_columns = [
    "scheduled_time",
    "consultation_start",
    "consultation_end"
]

for column in date_columns:
    appointments[column] = pd.to_datetime(
        appointments[column]
    )

staff["shift_start"] = pd.to_datetime(
    staff["shift_start"]
)

staff["shift_end"] = pd.to_datetime(
    staff["shift_end"]
)

doctor_shifts = staff[
    staff["role"] == "Doctor"
].sort_values("shift_start")

completed = appointments[
    appointments["status"] == "Completed"
].sort_values("scheduled_time")

corrected_appointments = 0

for doctor_id, group in completed.groupby("doctor_id"):

    shifts = doctor_shifts[
        doctor_shifts["staff_id"] == doctor_id
    ]

    slots = []

    for _, shift in shifts.iterrows():

        start = shift["shift_start"]
        end = shift["shift_end"]

        while start + pd.Timedelta(minutes=45) <= end:

            slots.append(start)
            start += pd.Timedelta(minutes=45)

    if len(slots) < len(group):
        raise ValueError(
            f"Insufficient appointment slots for {doctor_id}"
        )

    selected_slots = sorted(
        random.sample(slots, len(group))
    )

    for index, start in zip(group.index, selected_slots):

        duration = random.randint(10, 45)

        appointments.loc[index, "scheduled_time"] = start
        appointments.loc[index, "consultation_start"] = start

        appointments.loc[index, "consultation_end"] = (
            start + pd.Timedelta(minutes=duration)
        )

        corrected_appointments += 1

appointments["processed_at"] = processed_at

print("\n2. DOCTOR APPOINTMENTS CORRECTED")
print(f"Appointments rescheduled: {corrected_appointments}")


# 3. CORRECT PHARMACY STOCK MOVEMENTS

pharmacy["issued_at"] = pd.to_datetime(
    pharmacy["issued_at"]
)

pharmacy = pharmacy.sort_values(
    ["medicine_id", "issued_at", "prescription_id"]
)

pharmacy["opening_stock"] = 0
pharmacy["replenishment_quantity"] = 0

reorder_levels = medicines.set_index(
    "medicine_id"
)["reorder_level"].to_dict()

replenishments = 0

for medicine_id, group in pharmacy.groupby("medicine_id"):

    stock = 500

    reorder_level = reorder_levels[medicine_id]

    for index in group.index:

        quantity = int(pharmacy.loc[index, "quantity"])

        opening_stock = stock
        replenishment = 0

        if stock < quantity or (
            stock < reorder_level and random.random() < 0.35
        ):

            replenishment = random.randint(100, 300)
            replenishments += 1

        stock = opening_stock + replenishment - quantity

        pharmacy.loc[index, "opening_stock"] = opening_stock

        pharmacy.loc[
            index, "replenishment_quantity"
        ] = replenishment

        pharmacy.loc[index, "stock_level"] = stock

pharmacy["processed_at"] = processed_at

print("\n3. PHARMACY STOCK CORRECTED")
print(f"Pharmacy records: {len(pharmacy)}")
print(f"Recorded replenishments: {replenishments}")


# 4. VALIDATE CORRECTED DATA

assert (beds["status"] == "Occupied").sum() == len(active)

assert beds["visit_id"].dropna().is_unique

assert (pharmacy["stock_level"] >= 0).all()

assert (
    pharmacy["opening_stock"] +
    pharmacy["replenishment_quantity"] -
    pharmacy["quantity"] ==
    pharmacy["stock_level"]
).all()

# 5. SAVE CORRECTED SILVER DATASETS

beds.to_csv(
    SILVER / "beds.csv",
    index=False
)

appointments.to_csv(
    SILVER / "appointments.csv",
    index=False
)

pharmacy.to_csv(
    SILVER / "pharmacy.csv",
    index=False
)

# 6. SAVE CORRECTION REPORT

report = pd.DataFrame([
    {
        "dataset": "beds",
        "correction": "Assign beds to active inpatients",
        "records_processed": len(beds)
    },
    {
        "dataset": "appointments",
        "correction": "Schedule consultations within doctor shifts",
        "records_processed": corrected_appointments
    },
    {
        "dataset": "pharmacy",
        "correction": "Reconstruct stock with replenishments",
        "records_processed": len(pharmacy)
    }
])

report.to_csv(
    ROOT / "docs" / "data_correction_report.csv",
    index=False
)

print("\n" + "=" * 55)
print("DATA CONSISTENCY CORRECTIONS COMPLETED")
print("Original Bronze datasets preserved.")
print("Corrected Silver datasets saved.")
print("Correction report saved.")
print("=" * 55)
