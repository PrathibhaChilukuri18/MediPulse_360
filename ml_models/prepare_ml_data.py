import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SILVER = BASE / "data" / "silver"
OUTPUT = BASE / "data" / "gold" / "ml"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Load cleaned datasets
beds = pd.read_csv(SILVER / "bed_occupancy_history.csv")
visits = pd.read_csv(SILVER / "visits.csv")
pharmacy = pd.read_csv(SILVER / "pharmacy.csv")
medicines = pd.read_csv(SILVER / "medicines.csv")

print("=" * 60)
print("MEDIPULSE 360 - ML DATA PREPARATION")
print("=" * 60)

# MODEL 1 AND MODEL 3
# Bed demand and department overload

print("\n1. BED DEMAND AND DEPARTMENT OVERLOAD")
print("Historical records:", len(beds))
print("Columns:", beds.columns.tolist())

occupancy = beds["estimated_occupancy_rate"]

print("Average occupancy:", round(occupancy.mean(), 2))
print("Maximum occupancy:", round(occupancy.max(), 2))
print("Records above 75%:", (occupancy >= 75).sum())
print("Records above 90%:", (occupancy >= 90).sum())

beds.to_csv(
    OUTPUT / "bed_demand_data.csv",
    index=False
)

# MODEL 2
# Emergency waiting time spikes

visits["arrival_time"] = pd.to_datetime(
    visits["arrival_time"], format="mixed"
)

visits["triage_time"] = pd.to_datetime(
    visits["triage_time"], format="mixed"
)

emergency = visits[
    visits["department_id"] == "D001"
].copy()

emergency["waiting_minutes"] = (
    emergency["triage_time"] -
    emergency["arrival_time"]
).dt.total_seconds() / 60

emergency["date"] = emergency["arrival_time"].dt.date

daily_emergency = emergency.groupby("date").agg(
    emergency_arrivals=("visit_id", "count"),
    average_waiting_minutes=("waiting_minutes", "mean"),
    maximum_waiting_minutes=("waiting_minutes", "max")
).reset_index()

daily_emergency["waiting_spike"] = (
    daily_emergency["average_waiting_minutes"] > 60
).astype(int)

daily_emergency.to_csv(
    OUTPUT / "emergency_waiting_data.csv",
    index=False
)

print("\n2. EMERGENCY WAITING TIME")
print("Emergency visits:", len(emergency))
print("Historical days:", len(daily_emergency))
print(
    "Average waiting minutes:",
    round(emergency["waiting_minutes"].mean(), 2)
)
print(
    "Days with waiting spikes:",
    daily_emergency["waiting_spike"].sum()
)

# MODEL 4
# Pharmacy demand anomaly detection

pharmacy["issued_at"] = pd.to_datetime(
    pharmacy["issued_at"], format="mixed"
)

pharmacy["date"] = pharmacy["issued_at"].dt.normalize()

daily_pharmacy = pharmacy.groupby(
    ["date", "medicine_id"]
).agg(
    daily_demand=("quantity", "sum"),
    prescriptions=("prescription_id", "count")
).reset_index()

# Include days with zero demand
dates = pd.date_range(
    daily_pharmacy["date"].min(),
    daily_pharmacy["date"].max(),
    freq="D"
)

full_index = pd.MultiIndex.from_product(
    [dates, medicines["medicine_id"].unique()],
    names=["date", "medicine_id"]
)

daily_pharmacy = (
    daily_pharmacy
    .set_index(["date", "medicine_id"])
    .reindex(full_index, fill_value=0)
    .reset_index()
)

daily_pharmacy = daily_pharmacy.merge(
    medicines[["medicine_id", "medicine_name"]],
    on="medicine_id",
    how="left"
)

daily_pharmacy.to_csv(
    OUTPUT / "pharmacy_demand_data.csv",
    index=False
)

print("\n3. PHARMACY DEMAND")
print("Prescription records:", len(pharmacy))
print("Medicines:", pharmacy["medicine_id"].nunique())
print("Daily demand records:", len(daily_pharmacy))
print(
    "Average daily demand:",
    round(daily_pharmacy["daily_demand"].mean(), 2)
)
print(
    "Maximum daily demand:",
    daily_pharmacy["daily_demand"].max()
)

print("\n" + "=" * 60)
print("ML DATA PREPARATION COMPLETED")
print("Three training datasets saved")
print("=" * 60)