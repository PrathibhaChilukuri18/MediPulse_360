import pandas as pd
import numpy as np
import joblib
import json

from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    average_precision_score
)

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "gold" / "ml"
MODELS = BASE / "ml_models" / "saved_models"
DOCS = BASE / "docs"

MODELS.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    DATA / "emergency_waiting_data.csv"
)

df["date"] = pd.to_datetime(df["date"])

df = df.sort_values("date").reset_index(drop=True)

# Exclude the first and last potentially partial days
df = df.iloc[1:-1].copy()

# Create a continuous daily calendar
df = df.set_index("date").asfreq("D").reset_index()

df["day_of_week"] = df["date"].dt.dayofweek
df["month"] = df["date"].dt.month

df["waiting_lag_1"] = (
    df["average_waiting_minutes"].shift(1)
)

df["waiting_lag_7"] = (
    df["average_waiting_minutes"].shift(7)
)

df["arrivals_lag_1"] = (
    df["emergency_arrivals"].shift(1)
)

df["arrivals_lag_7"] = (
    df["emergency_arrivals"].shift(7)
)

df["waiting_rolling_7"] = (
    df["average_waiting_minutes"]
    .shift(1).rolling(7).mean()
)

df["arrivals_rolling_7"] = (
    df["emergency_arrivals"]
    .shift(1).rolling(7).mean()
)

features = [
    "day_of_week",
    "month",
    "waiting_lag_1",
    "waiting_lag_7",
    "arrivals_lag_1",
    "arrivals_lag_7",
    "waiting_rolling_7",
    "arrivals_rolling_7"
]

model_data = df.dropna(
    subset=features + ["waiting_spike"]
).copy()

split = int(len(model_data) * 0.8)

train = model_data.iloc[:split]
test = model_data.iloc[split:]

model = RandomForestClassifier(
    n_estimators=150,
    max_depth=6,
    min_samples_leaf=4,
    class_weight="balanced",
    random_state=42,
    n_jobs=1
)

model.fit(
    train[features],
    train["waiting_spike"]
)

predictions = model.predict(test[features])

probabilities = model.predict_proba(
    test[features]
)[:, 1]

actual = test["waiting_spike"]

accuracy = accuracy_score(actual, predictions)

precision = precision_score(
    actual, predictions, zero_division=0
)

recall = recall_score(
    actual, predictions, zero_division=0
)

f1 = f1_score(
    actual, predictions, zero_division=0
)

baseline_accuracy = accuracy_score(
    actual, np.zeros(len(actual))
)

print("=" * 60)
print("MEDIPULSE 360 - EMERGENCY WAITING PREDICTION")
print("=" * 60)

print("Training records:", len(train))
print("Testing records:", len(test))

print("Training spike days:", int(
    train["waiting_spike"].sum()
))

print("Testing spike days:", int(
    test["waiting_spike"].sum()
))

print("\nMODEL EVALUATION")
print("Accuracy:", round(accuracy, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1 Score:", round(f1, 4))
print("Baseline accuracy:", round(baseline_accuracy, 4))

print("\nConfusion matrix:")
print(confusion_matrix(
    actual, predictions, labels=[0, 1]
))

report = {
    "model": "Random Forest Classifier",
    "training_records": len(train),
    "testing_records": len(test),
    "accuracy": float(accuracy),
    "precision": float(precision),
    "recall": float(recall),
    "f1_score": float(f1),
    "baseline_accuracy": float(baseline_accuracy),
    "average_precision": float(
        average_precision_score(actual, probabilities)
    ),
    "waiting_spike_threshold_minutes": 60,
    "evaluation_type": "Chronological holdout"
}

with open(
    DOCS / "emergency_waiting_evaluation.json", "w"
) as file:
    json.dump(report, file, indent=4)

# Retrain using all complete historical days

model.fit(
    model_data[features],
    model_data["waiting_spike"]
)

joblib.dump(
    {"model": model, "features": features},
    MODELS / "emergency_waiting_model.joblib"
)

# Predict the next complete calendar day

last_date = df["date"].max()

forecast_date = last_date + pd.Timedelta(days=1)

row = pd.DataFrame([{
    "day_of_week": forecast_date.dayofweek,
    "month": forecast_date.month,
    "waiting_lag_1":
        df["average_waiting_minutes"].iloc[-1],
    "waiting_lag_7":
        df["average_waiting_minutes"].iloc[-7],
    "arrivals_lag_1":
        df["emergency_arrivals"].iloc[-1],
    "arrivals_lag_7":
        df["emergency_arrivals"].iloc[-7],
    "waiting_rolling_7":
        df["average_waiting_minutes"].tail(7).mean(),
    "arrivals_rolling_7":
        df["emergency_arrivals"].tail(7).mean()
}])

probability = float(
    model.predict_proba(row[features])[0][1]
)

if probability >= 0.7:
    risk = "High"
elif probability >= 0.4:
    risk = "Medium"
else:
    risk = "Low"

forecast = pd.DataFrame([{
    "forecast_date": forecast_date.date(),
    "department_id": "D001",
    "department_name": "Emergency",
    "spike_probability_percentage":
        round(probability * 100, 2),
    "waiting_spike_threshold_minutes": 60,
    "risk_level": risk,
    "generated_at":
        pd.Timestamp.now(tz="UTC").isoformat()
}])

forecast.to_csv(
    DATA / "emergency_waiting_forecast.csv",
    index=False
)

print("\nEMERGENCY WAITING FORECAST")
print(forecast.to_string(index=False))

print("\nModel saved successfully")
print("Forecast saved successfully")
print("Evaluation report saved successfully")

print("=" * 60)
print("EMERGENCY WAITING PREDICTION COMPLETED")
print("=" * 60)