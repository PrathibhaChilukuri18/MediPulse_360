import pandas as pd
import numpy as np
import joblib
import json

from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    average_precision_score,
    confusion_matrix
)

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "gold" / "ml"
MODELS = BASE / "ml_models" / "saved_models"
DOCS = BASE / "docs"

df = pd.read_csv(
    DATA / "emergency_waiting_data.csv"
)

df["date"] = pd.to_datetime(df["date"])

df = df.sort_values("date").iloc[1:-1].copy()

df = df.set_index("date").asfreq("D").reset_index()

df["day_of_week"] = df["date"].dt.dayofweek
df["month"] = df["date"].dt.month

for lag in [1, 7]:
    df[f"waiting_lag_{lag}"] = (
        df["average_waiting_minutes"].shift(lag)
    )

    df[f"arrivals_lag_{lag}"] = (
        df["emergency_arrivals"].shift(lag)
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

data = df.dropna(
    subset=features + ["waiting_spike"]
).copy()

split1 = int(len(data) * 0.6)
split2 = int(len(data) * 0.8)

train = data.iloc[:split1]
validation = data.iloc[split1:split2]
test = data.iloc[split2:]

models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=150,
        max_depth=5,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=1
    ),
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=42
        )
    )
}

results = []

for name, model in models.items():

    model.fit(
        train[features],
        train["waiting_spike"]
    )

    probabilities = model.predict_proba(
        validation[features]
    )[:, 1]

    for threshold in np.arange(0.10, 0.81, 0.05):

        predictions = (
            probabilities >= threshold
        ).astype(int)

        score = f1_score(
            validation["waiting_spike"],
            predictions,
            zero_division=0
        )

        results.append({
            "model": name,
            "threshold": round(float(threshold), 2),
            "validation_f1": float(score)
        })

comparison = pd.DataFrame(results)

comparison.to_csv(
    DOCS / "emergency_model_comparison.csv",
    index=False
)

best = comparison.sort_values(
    "validation_f1",
    ascending=False
).iloc[0]

model_name = best["model"]
threshold = float(best["threshold"])

model = models[model_name]

development = pd.concat([train, validation])

model.fit(
    development[features],
    development["waiting_spike"]
)

probabilities = model.predict_proba(
    test[features]
)[:, 1]

predictions = (
    probabilities >= threshold
).astype(int)

actual = test["waiting_spike"]

report = {
    "selected_model": model_name,
    "selected_threshold": threshold,
    "validation_f1": float(best["validation_f1"]),
    "accuracy": float(
        accuracy_score(actual, predictions)
    ),
    "precision": float(
        precision_score(
            actual, predictions, zero_division=0
        )
    ),
    "recall": float(
        recall_score(
            actual, predictions, zero_division=0
        )
    ),
    "f1_score": float(
        f1_score(
            actual, predictions, zero_division=0
        )
    ),
    "average_precision": float(
        average_precision_score(actual, probabilities)
    ),
    "baseline_average_precision": float(actual.mean()),
    "training_records": len(train),
    "validation_records": len(validation),
    "testing_records": len(test),
    "confusion_matrix": confusion_matrix(
        actual, predictions, labels=[0, 1]
    ).tolist()
}

print("=" * 60)
print("MEDIPULSE 360 - IMPROVED EMERGENCY MODEL")
print("=" * 60)

for key, value in report.items():
    print(f"{key}: {value}")

with open(
    DOCS / "emergency_improved_evaluation.json", "w"
) as file:
    json.dump(report, file, indent=4)

# Save candidate model separately
joblib.dump(
    {
        "model": model,
        "features": features,
        "threshold": threshold,
        "evaluation": report
    },
    MODELS / "emergency_candidate_model.joblib"
)

print("=" * 60)
print("MODEL COMPARISON COMPLETED")
print("=" * 60)