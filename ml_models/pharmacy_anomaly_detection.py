import pandas as pd
import numpy as np
import joblib
import json

from pathlib import Path
from sklearn.ensemble import IsolationForest

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "gold" / "ml"
MODELS = BASE / "ml_models" / "saved_models"
DOCS = BASE / "docs"

MODELS.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    DATA / "pharmacy_demand_data.csv"
)

df["date"] = pd.to_datetime(df["date"])

# Exclude potentially incomplete first and last days

df = df[
    (df["date"] > df["date"].min()) &
    (df["date"] < df["date"].max())
].copy()

df = df.sort_values(
    ["medicine_id", "date"]
).reset_index(drop=True)

# Historical demand features

group = df.groupby("medicine_id")["daily_demand"]

df["average_demand_7"] = group.transform(
    lambda x: x.shift(1).rolling(7).mean()
)

df["average_demand_14"] = group.transform(
    lambda x: x.shift(1).rolling(14).mean()
)

df["demand_std_14"] = group.transform(
    lambda x: x.shift(1).rolling(14).std()
)

df["demand_ratio"] = (
    df["daily_demand"] /
    df["average_demand_14"].clip(lower=1)
)

df["demand_zscore"] = (
    df["daily_demand"] -
    df["average_demand_14"]
) / df["demand_std_14"].clip(lower=1)

features = [
    "daily_demand",
    "prescriptions",
    "average_demand_7",
    "average_demand_14",
    "demand_ratio",
    "demand_zscore"
]

data = df.dropna(subset=features).copy()

# Chronological training and testing

dates = sorted(data["date"].unique())

split_date = dates[int(len(dates) * 0.8)]

train = data[data["date"] < split_date].copy()

test = data[data["date"] >= split_date].copy()

model = IsolationForest(
    n_estimators=200,
    contamination=0.05,
    random_state=42,
    n_jobs=1
)

model.fit(train[features])

test["anomaly_prediction"] = model.predict(
    test[features]
)

test["anomaly_score"] = -model.decision_function(
    test[features]
)

test["demand_status"] = np.where(
    test["anomaly_prediction"] == -1,
    "Anomaly",
    "Normal"
)

print("=" * 60)
print("MEDIPULSE 360 - PHARMACY ANOMALY DETECTION")
print("=" * 60)

print("Training records:", len(train))
print("Testing records:", len(test))

print("\nTESTING ANOMALY DISTRIBUTION")
print(test["demand_status"].value_counts())

# Controlled anomaly injection test
# Artificial cases are kept separate from real records

injected = test.sample(
    n=min(30, len(test)),
    random_state=42
).copy()

injected["original_demand"] = (
    injected["daily_demand"]
)

injected["daily_demand"] = np.maximum(
    injected["daily_demand"] * 5,
    injected["average_demand_14"] * 5
).round().astype(int)

injected["prescriptions"] = (
    injected["prescriptions"] * 5
).clip(lower=5)

injected["demand_ratio"] = (
    injected["daily_demand"] /
    injected["average_demand_14"].clip(lower=1)
)

injected["demand_zscore"] = (
    injected["daily_demand"] -
    injected["average_demand_14"]
) / injected["demand_std_14"].clip(lower=1)

injected["anomaly_prediction"] = model.predict(
    injected[features]
)

injected["detected"] = (
    injected["anomaly_prediction"] == -1
)

injected["scenario_type"] = (
    "Artificial demand spike"
)

detected = int(injected["detected"].sum())

detection_rate = (
    detected / len(injected) * 100
)

injected.to_csv(
    DATA / "pharmacy_anomaly_stress_test.csv",
    index=False
)

print("\nCONTROLLED STRESS TEST")

print("Injected anomalies:", len(injected))
print("Detected anomalies:", detected)
print("Detection rate:", round(detection_rate, 2), "%")

# Save evaluated historical records

test.to_csv(
    DATA / "pharmacy_anomaly_test_results.csv",
    index=False
)

# Retrain final model on all complete historical data

model.fit(data[features])

joblib.dump(
    {
        "model": model,
        "features": features
    },
    MODELS / "pharmacy_anomaly_model.joblib"
)

# Score historical demand for dashboard demonstration

data["anomaly_prediction"] = model.predict(
    data[features]
)

data["anomaly_score"] = -model.decision_function(
    data[features]
)

data["demand_status"] = np.where(
    data["anomaly_prediction"] == -1,
    "Anomaly",
    "Normal"
)

conditions = [
    (data["anomaly_prediction"] == -1) &
    (data["demand_ratio"] >= 2),

    (data["anomaly_prediction"] == -1) &
    (data["demand_ratio"] > 1),

    data["anomaly_prediction"] == -1
]

data["risk_level"] = np.select(
    conditions,
    ["High", "Medium", "Review"],
    default="Normal"
)

data["recommended_action"] = data[
    "risk_level"
].map({
    "High": "Review stock and replenishment urgently",
    "Medium": "Review unusual medicine demand",
    "Review": "Investigate unusual demand pattern",
    "Normal": "Continue routine monitoring"
})

data["evaluation_scope"] = "Historical fitted scores"

data.to_csv(
    DATA / "pharmacy_anomaly_results.csv",
    index=False
)

# Latest complete day for all medicines

latest_date = data["date"].max()

latest = data[
    data["date"] == latest_date
].copy()

latest.to_csv(
    DATA / "pharmacy_anomaly_latest.csv",
    index=False
)

# Validation checks

checks = {
    "training_records_available": len(train) > 0,
    "testing_records_available": len(test) > 0,
    "chronological_split":
        bool(train["date"].max() < test["date"].min()),
    "all_15_medicines":
        data["medicine_id"].nunique() == 15,
    "no_missing_features":
        bool(data[features].notna().all().all()),
    "no_negative_demand":
        bool((data["daily_demand"] >= 0).all()),
    "latest_15_medicines": len(latest) == 15,
    "stress_test_30_records": len(injected) == 30
}

report = {
    "model": "Isolation Forest",
    "training_records": len(train),
    "testing_records": len(test),
    "test_anomalies": int(
        (test["anomaly_prediction"] == -1).sum()
    ),
    "contamination_assumption": 0.05,
    "injected_anomalies": len(injected),
    "detected_injected_anomalies": detected,
    "stress_detection_rate_percentage":
        round(detection_rate, 2),
    "validation_checks": checks,
    "all_checks_passed": all(checks.values()),
    "limitation": (
        "No labelled real anomalies are available. "
        "Artificial spike detection does not establish "
        "real-world model accuracy."
    )
}

with open(
    DOCS / "pharmacy_anomaly_evaluation.json", "w"
) as file:
    json.dump(report, file, indent=4)

print("\nLATEST MEDICINE DEMAND STATUS")

print(latest[[
    "medicine_name",
    "daily_demand",
    "average_demand_14",
    "demand_status",
    "risk_level"
]].round(2).to_string(index=False))

print("\nVALIDATION CHECKS")

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print("\nValidation checks passed:", sum(checks.values()))
print("Total validation checks:", len(checks))

print("\nModel saved successfully")
print("Anomaly results saved successfully")
print("Evaluation report saved successfully")

print("=" * 60)
print("PHARMACY ANOMALY DETECTION COMPLETED")
print("=" * 60)