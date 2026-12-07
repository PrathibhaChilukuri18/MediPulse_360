
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"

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

foreign_keys = {
    "patient_id": "patients",
    "doctor_id": "doctors",
    "department_id": "departments",
    "ward_id": "wards",
    "visit_id": "visits",
    "medicine_id": "medicines",
    "shift_id": "shifts"
}

date_fields = ["registration_date"]

timestamp_fields = [
    "scheduled_time", "consultation_start",
    "consultation_end", "arrival_time",
    "triage_time", "admission_time",
    "discharge_time", "occupied_since",
    "released_at", "snapshot_time",
    "ordered_at", "completed_at",
    "issued_at", "shift_start",
    "shift_end", "timestamp", "processed_at"
]

dictionary = []

for file in sorted(SILVER.glob("*.csv")):

    df = pd.read_csv(file)
    table = file.stem

    for column in df.columns:

        if column in date_fields:
            data_type = "DATE"

        elif column in timestamp_fields:
            data_type = "TIMESTAMP"

        elif column in ["start_time", "end_time"]:
            data_type = "TIME"

        elif pd.api.types.is_bool_dtype(df[column]):
            data_type = "BOOLEAN"

        elif pd.api.types.is_integer_dtype(df[column]):
            data_type = "INTEGER"

        elif pd.api.types.is_float_dtype(df[column]):
            data_type = "FLOAT"

        else:
            data_type = "STRING"

        key_type = ""
        reference = ""

        if column in primary_keys.get(table, []):
            key_type = "Primary Key"

        elif column in foreign_keys:
            key_type = "Foreign Key"
            reference = foreign_keys[column]

        values = df[column].dropna()

        dictionary.append({
            "table_name": table,
            "column_name": column,
            "data_type": data_type,
            "key_type": key_type,
            "reference_table": reference,
            "missing_values": df[column].isna().sum(),
            "unique_values": df[column].nunique(),
            "sample_value": (
                str(values.iloc[0])
                if not values.empty else ""
            )
        })

report = pd.DataFrame(dictionary)

output = ROOT / "docs" / "data_dictionary.csv"

report.to_csv(output, index=False)

print("=" * 50)
print("DATA DICTIONARY CREATED SUCCESSFULLY")
print(f"Total tables: {report['table_name'].nunique()}")
print(f"Total columns documented: {len(report)}")
print(f"Location: {output}")
print("=" * 50)
