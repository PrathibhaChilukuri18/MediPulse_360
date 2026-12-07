
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"

SILVER.mkdir(parents=True, exist_ok=True)

date_columns = {
    "patients": ["registration_date"],
    "appointments": [
        "scheduled_time",
        "consultation_start",
        "consultation_end"
    ],
    "visits": [
        "arrival_time",
        "triage_time",
        "admission_time",
        "discharge_time"
    ],
    "beds": [
        "occupied_since",
        "released_at",
        "snapshot_time"
    ],
    "labs": ["ordered_at", "completed_at"],
    "pharmacy": ["issued_at"],
    "staff": ["shift_start", "shift_end"],
    "emergency_events": ["timestamp"]
}

summary = []

for file in sorted(BRONZE.glob("*.csv")):

    df = pd.read_csv(file)

    original_rows = len(df)

    # Standardize column names
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    # Remove unnecessary spaces
    for column in df.select_dtypes(
        include=["object", "string"]
    ).columns:
        df[column] = df[column].str.strip()

    # Remove exact duplicate records
    df = df.drop_duplicates().copy()

    # Standardize date and time columns
    for column in date_columns.get(file.stem, []):

        original = df[column].copy()

        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

        invalid = original.notna() & df[column].isna()

        if invalid.any():
            raise ValueError(
                f"{file.name}: Invalid dates in {column}"
            )

    # Add audit columns
    df["source_file"] = file.name
    df["processed_at"] = pd.Timestamp.now(tz="UTC")

    # Preserve meaningful missing values

    # Save standardized Silver data
    output = SILVER / f"{file.stem}.csv"

    df.to_csv(output, index=False)

    summary.append({
        "dataset": file.stem,
        "bronze_rows": original_rows,
        "silver_rows": len(df),
        "duplicates_removed": original_rows - len(df)
    })

    print(
        f"{file.stem}: {len(df)} records cleaned"
    )

report = pd.DataFrame(summary)

report.to_csv(
    ROOT / "docs" / "cleaning_report.csv",
    index=False
)

print("\n" + "=" * 50)
print("SILVER LAYER CREATED SUCCESSFULLY")
print(f"Total datasets: {len(report)}")
print(f"Total records: {report['silver_rows'].sum()}")
print("=" * 50)
