
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bronze"

files = sorted(DATA.glob("*.csv"))

summary = []

for file in files:

    df = pd.read_csv(file)

    summary.append({
        "Dataset": file.name,
        "Rows": len(df),
        "Columns": len(df.columns),
        "Missing Values": df.isnull().sum().sum(),
        "Duplicate Rows": df.duplicated().sum()
    })

report = pd.DataFrame(summary)

print("\nMEDIPULSE 360 - DATA VALIDATION")
print("=" * 85)
print(report.to_string(index=False))
print("=" * 85)

print(f"\nTotal datasets: {len(files)}")
print(f"Total records: {report['Rows'].sum()}")

output = ROOT / "docs" / "data_validation_report.csv"

report.to_csv(output, index=False)

print("\nValidation report saved successfully.")
print(f"Location: {output}")
