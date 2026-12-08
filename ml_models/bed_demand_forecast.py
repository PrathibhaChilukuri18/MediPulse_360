import pandas as pd
import numpy as np
import joblib
import json

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "gold" / "ml"
MODELS = BASE / "ml_models" / "saved_models"
DOCS = BASE / "docs"

MODELS.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA / "bed_demand_data.csv")

df["date"] = pd.to_datetime(df["date"])

df = df.sort_values(
    ["department_id", "date"]
).reset_index(drop=True)

features = [
    "department_code",
    "day_of_week",
    "month",
    "total_beds",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_7",
    "rolling_14"
]

department_codes = {
    department: i
    for i, department in enumerate(
        sorted(df["department_id"].unique())
    )
}

df["department_code"] = df["department_id"].map(
    department_codes
)

df["day_of_week"] = df["date"].dt.dayofweek
df["month"] = df["date"].dt.month

group = df.groupby("department_id")["bed_demand"]

df["lag_1"] = group.shift(1)
df["lag_7"] = group.shift(7)
df["lag_14"] = group.shift(14)

df["rolling_7"] = group.transform(
    lambda x: x.shift(1).rolling(7).mean()
)

df["rolling_14"] = group.transform(
    lambda x: x.shift(1).rolling(14).mean()
)

model_data = df.dropna(
    subset=features + ["bed_demand"]
).copy()

# Chronological training and testing split

dates = sorted(model_data["date"].unique())
split_date = dates[int(len(dates) * 0.8)]

train = model_data[
    model_data["date"] < split_date
]

test = model_data[
    model_data["date"] >= split_date
]

X_train = train[features]
y_train = train["bed_demand"]

X_test = test[features]
y_test = test["bed_demand"]

model = RandomForestRegressor(
    n_estimators=150,
    max_depth=10,
    min_samples_leaf=3,
    random_state=42,
    n_jobs=1
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)

mae = mean_absolute_error(y_test, predictions)

rmse = np.sqrt(
    mean_squared_error(y_test, predictions)
)

r2 = r2_score(y_test, predictions)

baseline_mae = mean_absolute_error(
    y_test, test["lag_1"]
)

print("=" * 60)
print("MEDIPULSE 360 - BED DEMAND FORECAST")
print("=" * 60)

print("Training records:", len(train))
print("Testing records:", len(test))

print("\nMODEL EVALUATION")
print("MAE:", round(mae, 3))
print("RMSE:", round(rmse, 3))
print("R2 Score:", round(r2, 3))
print("Baseline MAE:", round(baseline_mae, 3))

# Retrain on all available historical data

model.fit(
    model_data[features],
    model_data["bed_demand"]
)

joblib.dump(
    {
        "model": model,
        "features": features,
        "department_codes": department_codes
    },
    MODELS / "bed_demand_model.joblib"
)

# Generate seven-day recursive forecasts

forecast_records = []

for department_id, history in df.groupby(
    "department_id"
):

    history = history.sort_values("date")

    demand_history = history[
        "bed_demand"
    ].tolist()

    last_date = history["date"].max()

    department_name = history[
        "department_name"
    ].iloc[-1]

    capacity = int(
        history["total_beds"].iloc[-1]
    )

    for day in range(1, 8):

        forecast_date = last_date + pd.Timedelta(
            days=day
        )

        row = pd.DataFrame([{
            "department_code":
                department_codes[department_id],
            "day_of_week":
                forecast_date.dayofweek,
            "month":
                forecast_date.month,
            "total_beds": capacity,
            "lag_1": demand_history[-1],
            "lag_7": demand_history[-7],
            "lag_14": demand_history[-14],
            "rolling_7":
                np.mean(demand_history[-7:]),
            "rolling_14":
                np.mean(demand_history[-14:])
        }])

        predicted = max(
            0,
            float(model.predict(row[features])[0])
        )

        demand_history.append(predicted)

        predicted_beds = int(np.ceil(predicted))

        occupancy = (
            predicted_beds / capacity
        ) * 100

        if occupancy >= 90:
            risk = "Critical"
        elif occupancy >= 75:
            risk = "High"
        else:
            risk = "Normal"

        forecast_records.append({
            "forecast_date":
                forecast_date.date(),
            "department_id": department_id,
            "department_name": department_name,
            "forecast_day": day,
            "total_beds": capacity,
            "predicted_bed_demand": predicted_beds,
            "predicted_occupancy_percentage":
                round(occupancy, 2),
            "predicted_excess_demand":
                max(0, predicted_beds - capacity),
            "overload_risk": risk,
            "generated_at":
                pd.Timestamp.now(tz="UTC").isoformat()
        })

forecast = pd.DataFrame(forecast_records)

forecast.to_csv(
    DATA / "bed_demand_forecast.csv",
    index=False
)

report = {
    "model": "Random Forest Regressor",
    "training_records": len(train),
    "testing_records": len(test),
    "mae": round(float(mae), 4),
    "rmse": round(float(rmse), 4),
    "r2": round(float(r2), 4),
    "baseline_mae": round(float(baseline_mae), 4),
    "forecast_records": len(forecast),
    "forecast_days": 7,
    "departments": int(
        forecast["department_id"].nunique()
    ),
    "evaluation_type": "One-step chronological holdout"
}

with open(
    DOCS / "bed_forecast_evaluation.json", "w"
) as file:
    json.dump(report, file, indent=4)

print("\nSEVEN-DAY FORECAST")

summary = forecast.groupby("forecast_date").agg(
    predicted_beds=("predicted_bed_demand", "sum"),
    total_capacity=("total_beds", "sum")
)

print(summary.to_string())

print("\nForecast records:", len(forecast))

print("\nOverload risk distribution:")
print(forecast["overload_risk"].value_counts())

print("\nModel saved successfully")
print("Forecast saved successfully")
print("Evaluation report saved successfully")

print("=" * 60)
print("BED DEMAND FORECAST COMPLETED")
print("=" * 60)