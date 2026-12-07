
import pandas as pd
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

random.seed(42)
fake = Faker("en_IN")
Faker.seed(42)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "bronze"
OUTPUT.mkdir(parents=True, exist_ok=True)

END_DATE = datetime.now().replace(microsecond=0)
START_DATE = END_DATE - timedelta(days=365)


def random_date(start, end):
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, max(0, seconds)))


def save_data(records, filename):
    df = pd.DataFrame(records)
    df.to_csv(OUTPUT / filename, index=False)
    print(f"{filename}: {len(df)} records generated")


# 1. DEPARTMENTS

department_names = [
    "Emergency", "Cardiology", "Neurology",
    "Orthopedics", "General Medicine",
    "Pediatrics", "Gynecology", "Oncology"
]

departments = []

for i, name in enumerate(department_names, 1):
    departments.append({
        "department_id": f"D{i:03d}",
        "department_name": name,
        "department_capacity": random.randint(25, 60)
    })

save_data(departments, "departments.csv")


# 2. DOCTORS

doctors = []

for i in range(1, 81):
    department = random.choice(departments)

    doctors.append({
        "doctor_id": f"DOC{i:04d}",
        "doctor_name": fake.name(),
        "department_id": department["department_id"],
        "specialization": department["department_name"]
    })

save_data(doctors, "doctors.csv")


# 3. WARDS

wards = []

for i, department in enumerate(departments, 1):
    wards.append({
        "ward_id": f"W{i:03d}",
        "ward_name": department["department_name"] + " Ward",
        "department_id": department["department_id"]
    })

save_data(wards, "wards.csv")


# 4. MEDICINES

medicine_names = [
    "Paracetamol", "Amoxicillin", "Insulin",
    "Metformin", "Aspirin", "Atorvastatin",
    "Omeprazole", "Salbutamol", "Ceftriaxone",
    "Ibuprofen", "Amlodipine", "Azithromycin",
    "Heparin", "Pantoprazole", "Cetirizine"
]

medicines = []

for i, name in enumerate(medicine_names, 1):
    medicines.append({
        "medicine_id": f"M{i:03d}",
        "medicine_name": name,
        "reorder_level": random.randint(30, 100),
        "critical_medicine": name in [
            "Insulin", "Heparin", "Ceftriaxone"
        ]
    })

save_data(medicines, "medicines.csv")


# 5. SHIFTS

shifts = [
    {
        "shift_id": "SH001",
        "shift_name": "Morning",
        "start_time": "06:00:00",
        "end_time": "14:00:00"
    },
    {
        "shift_id": "SH002",
        "shift_name": "Evening",
        "start_time": "14:00:00",
        "end_time": "22:00:00"
    },
    {
        "shift_id": "SH003",
        "shift_name": "Night",
        "start_time": "22:00:00",
        "end_time": "06:00:00"
    }
]

save_data(shifts, "shifts.csv")


# 6. PATIENTS

patients = []

for i in range(1, 5001):
    patients.append({
        "patient_id": f"P{i:05d}",
        "age_band": random.choice([
            "0-17", "18-30", "31-45",
            "46-60", "61-75", "76+"
        ]),
        "gender_band": random.choice([
            "Male", "Female", "Other"
        ]),
        "city": random.choice([
            "Bengaluru", "Mysuru", "Chennai",
            "Hyderabad", "Mumbai", "Delhi"
        ]),
        "risk_group": random.choices(
            ["Low", "Medium", "High"],
            weights=[50, 35, 15]
        )[0],
        "registration_date": random_date(
            START_DATE - timedelta(days=365),
            START_DATE
        ).date()
    })

save_data(patients, "patients.csv")


# 7. APPOINTMENTS

appointments = []

for i in range(1, 15001):

    doctor = random.choice(doctors)

    scheduled = random_date(
        START_DATE,
        END_DATE - timedelta(hours=2)
    )

    status = random.choices(
        ["Completed", "Cancelled", "No Show"],
        weights=[80, 12, 8]
    )[0]

    consultation_start = None
    consultation_end = None

    if status == "Completed":
        consultation_start = scheduled + timedelta(
            minutes=random.randint(0, 30)
        )
        consultation_end = consultation_start + timedelta(
            minutes=random.randint(10, 45)
        )

    appointments.append({
        "appointment_id": f"A{i:06d}",
        "patient_id": random.choice(patients)["patient_id"],
        "doctor_id": doctor["doctor_id"],
        "department_id": doctor["department_id"],
        "scheduled_time": scheduled,
        "status": status,
        "consultation_start": consultation_start,
        "consultation_end": consultation_end
    })

save_data(appointments, "appointments.csv")


# 8. VISITS

visits = []

for i in range(1, 20001):

    department = random.choice(departments)

    arrival = random_date(
        START_DATE,
        END_DATE - timedelta(hours=2)
    )

    triage = arrival + timedelta(
        minutes=random.randint(5, 90)
    )

    visit_type = random.choices(
        ["Inpatient", "Outpatient"],
        weights=[35, 65]
    )[0]

    admission = None
    discharge = None

    if visit_type == "Inpatient":
        admission = triage
        planned_discharge = admission + timedelta(
            hours=random.randint(12, 168)
        )
    else:
        planned_discharge = triage + timedelta(
            minutes=random.randint(15, 60)
        )

    if planned_discharge <= END_DATE:
        discharge = planned_discharge
        status = "Discharged"
    else:
        status = "Active"

    visits.append({
        "visit_id": f"V{i:06d}",
        "patient_id": random.choice(patients)["patient_id"],
        "department_id": department["department_id"],
        "arrival_time": arrival,
        "triage_time": triage,
        "admission_time": admission,
        "discharge_time": discharge,
        "visit_type": visit_type,
        "status": status
    })

save_data(visits, "visits.csv")


# 9. BEDS

beds = []

for i in range(1, 301):

    ward = random.choice(wards)

    status = random.choices(
        ["Occupied", "Available", "Maintenance"],
        weights=[78, 19, 3]
    )[0]

    beds.append({
        "bed_id": f"B{i:04d}",
        "ward_id": ward["ward_id"],
        "bed_type": random.choice([
            "General", "ICU", "Private"
        ]),
        "status": status,
        "occupied_since": (
            END_DATE - timedelta(hours=random.randint(1, 120))
            if status == "Occupied" else None
        ),
        "released_at": (
            END_DATE - timedelta(hours=random.randint(1, 24))
            if status == "Available" else None
        ),
        "snapshot_time": END_DATE
    })

save_data(beds, "beds.csv")


# 10. LABS

test_types = {
    "Blood Test": 120,
    "Urine Test": 120,
    "X-Ray": 60,
    "MRI": 240,
    "CT Scan": 180,
    "Liver Function Test": 180,
    "Kidney Function Test": 180
}

labs = []

for i in range(1, 12001):

    visit = random.choice(visits)
    test = random.choice(list(test_types))

    ordered = visit["triage_time"]

    planned_completion = ordered + timedelta(
        minutes=random.randint(20, 480)
    )

    completed = (
        planned_completion
        if planned_completion <= END_DATE
        else None
    )

    labs.append({
        "lab_id": f"L{i:06d}",
        "visit_id": visit["visit_id"],
        "test_type": test,
        "ordered_at": ordered,
        "completed_at": completed,
        "result_status": (
            "Completed" if completed else "Pending"
        ),
        "sla_minutes": test_types[test]
    })

save_data(labs, "labs.csv")


# 11. PHARMACY

pharmacy = []

for i in range(1, 15001):

    medicine = random.choice(medicines)
    visit = random.choice(visits)

    pharmacy.append({
        "medicine_id": medicine["medicine_id"],
        "prescription_id": f"RX{i:06d}",
        "visit_id": visit["visit_id"],
        "quantity": random.randint(1, 20),
        "issued_at": visit["triage_time"],
        "stock_level": random.randint(0, 500)
    })

save_data(pharmacy, "pharmacy.csv")


# 12. STAFF

staff = []

staff_members = [
    {
        "staff_id": doctor["doctor_id"],
        "role": "Doctor",
        "department_id": doctor["department_id"]
    }
    for doctor in doctors
]

for i in range(1, 171):
    staff_members.append({
        "staff_id": f"S{i:04d}",
        "role": random.choice([
            "Nurse", "Lab Technician",
            "Pharmacist", "Administrator"
        ]),
        "department_id": random.choice(
            departments
        )["department_id"]
    })

for member in staff_members:

    for day in range(365):

        shift_date = START_DATE + timedelta(days=day)

        if shift_date.weekday() >= 5:
            continue

        shift_start = shift_date.replace(
            hour=6, minute=0, second=0
        )

        shift_end = shift_start + timedelta(hours=8)

        staff.append({
            **member,
            "shift_id": "SH001",
            "shift_start": shift_start,
            "shift_end": shift_end
        })

save_data(staff, "staff.csv")


# 13. EMERGENCY EVENTS

emergency_events = []

emergency_visits = [
    visit for visit in visits
    if visit["department_id"] == "D001"
]

for i, visit in enumerate(emergency_visits, 1):

    emergency_events.append({
        "event_id": f"E{i:06d}",
        "visit_id": visit["visit_id"],
        "timestamp": visit["arrival_time"],
        "severity": random.choices(
            ["Low", "Medium", "High", "Critical"],
            weights=[30, 40, 20, 10]
        )[0],
        "department": "Emergency",
        "disposition": (
            "Admitted"
            if visit["visit_type"] == "Inpatient"
            else "Outpatient"
        )
    })

save_data(emergency_events, "emergency_events.csv")


print("\n" + "=" * 50)
print("MEDIPULSE 360 DATA GENERATION COMPLETED")
print("All 13 CSV files generated successfully.")
print(f"Output location: {OUTPUT}")
print("=" * 50)
