
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"

# Load existing datasets
visits = pd.read_csv(SILVER / "visits.csv")
beds = pd.read_csv(SILVER / "beds.csv")
wards = pd.read_csv(SILVER / "wards.csv")
departments = pd.read_csv(SILVER / "departments.csv")

# Convert timestamps
visits["admission_time"] = pd.to_datetime(
    visits["admission_time"]
)

visits["discharge_time"] = pd.to_datetime(
    visits["discharge_time"]
)

beds["snapshot_time"] = pd.to_datetime(
    beds["snapshot_time"]
)

# Select inpatient visits
inpatients = visits[
    visits["visit_type"] == "Inpatient"
].copy()

# Calculate department bed capacity
bed_details = beds.merge(
    wards[["ward_id", "department_id"]],
    on="ward_id",
    how="left"
)

capacity = (
    bed_details.groupby("department_id")
    ["bed_id"].nunique().to_dict()
)

# Define historical date range
snapshot_time = beds["snapshot_time"].max()

end_date = snapshot_time.normalize() - pd.Timedelta(days=1)

start_date = end_date - pd.Timedelta(days=364)

dates = pd.date_range(
    start=start_date,
    end=end_date,
    freq="D"
)

history = []

# Calculate daily bed demand by department
for date in dates:

    next_day = date + pd.Timedelta(days=1)

    for _, department in departments.iterrows():

        department_id = department["department_id"]

        dept_visits = inpatients[
            inpatients["department_id"] == department_id
        ]

        total_beds = capacity.get(department_id, 0)

        # Patients requiring beds at the end of the day
        demand = (
            (dept_visits["admission_time"] < next_day)
            &
            (
                dept_visits["discharge_time"].isna()
                |
                (dept_visits["discharge_time"] >= next_day)
            )
        ).sum()

        # Daily admissions
        admissions = (
            (dept_visits["admission_time"] >= date)
            &
            (dept_visits["admission_time"] < next_day)
        ).sum()

        # Daily discharges
        discharges = (
            (dept_visits["discharge_time"] >= date)
            &
            (dept_visits["discharge_time"] < next_day)
        ).sum()

        # Estimated occupancy and unmet demand
        occupied_beds = min(demand, total_beds)

        available_beds = total_beds - occupied_beds

        excess_demand = max(demand - total_beds, 0)

        occupancy_rate = (
            round(occupied_beds / total_beds * 100, 2)
            if total_beds > 0 else 0
        )

        history.append({
            "date": date.date(),
            "department_id": department_id,
            "department_name": department["department_name"],
            "total_beds": total_beds,
            "bed_demand": demand,
            "estimated_occupied_beds": occupied_beds,
            "estimated_available_beds": available_beds,
            "excess_demand": excess_demand,
            "estimated_occupancy_rate": occupancy_rate,
            "admissions": admissions,
            "discharges": discharges,
            "source_file": "visits.csv;beds.csv;wards.csv;departments.csv",
            "processed_at": pd.Timestamp.now(tz="UTC")
        })

# Create historical dataset
df = pd.DataFrame(history)

output = SILVER / "bed_occupancy_history.csv"

df.to_csv(output, index=False)

print("\n" + "=" * 55)
print("HISTORICAL BED DEMAND CREATED SUCCESSFULLY")
print("=" * 55)

print(f"Historical days: {df['date'].nunique()}")
print(f"Departments: {df['department_id'].nunique()}")
print(f"Total records: {len(df)}")
print(f"Total hospital beds: {sum(capacity.values())}")

print(
    f"Average estimated occupancy: "
    f"{df['estimated_occupancy_rate'].mean():.2f}%"
)

print(
    f"Department-days with excess demand: "
    f"{(df['excess_demand'] > 0).sum()}"
)

print(f"Location: {output}")
print("=" * 55)
