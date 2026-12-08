import pandas as pd
import numpy as np
import json

from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "gold" / "ml"
DOCS = BASE / "docs"

forecast = pd.read_csv(
    DATA / "bed_demand_forecast.csv"
)

history = pd.read_csv(
    DATA / "bed_demand_data.csv"
)

def classify_risk(occupancy):

    if occupancy >= 100:
        return "Overloaded"

    elif occupancy >= 90:
        return "Critical"

    elif occupancy >= 75:
        return "High"

    elif occupancy >= 60:
        return "Moderate"

    else:
        return "Normal"


# Department overload prediction

risk = forecast.copy()

risk["predicted_occupancy_percentage"] = (
    risk["predicted_bed_demand"] /
    risk["total_beds"] * 100
).round(2)

risk["overload_risk"] = (
    risk["predicted_occupancy_percentage"]
    .apply(classify_risk)
)

risk["remaining_capacity"] = (
    risk["total_beds"] -
    risk["predicted_bed_demand"]
).clip(lower=0)

risk["additional_beds_required"] = (
    risk["predicted_bed_demand"] -
    risk["total_beds"]
).clip(lower=0)

recommendations = {
    "Normal": "Continue routine monitoring",
    "Moderate": "Monitor demand and staffing",
    "High": "Review bed availability and staffing",
    "Critical": "Prepare additional capacity",
    "Overloaded": "Escalate capacity and staffing review"
}

risk["recommended_action"] = (
    risk["overload_risk"].map(recommendations)
)

risk.to_csv(
    DATA / "department_overload_forecast.csv",
    index=False
)

# Department-level summary

summary = risk.groupby(
    ["department_id", "department_name"]
).agg(
    total_beds=("total_beds", "first"),
    average_predicted_demand=(
        "predicted_bed_demand", "mean"
    ),
    peak_predicted_demand=(
        "predicted_bed_demand", "max"
    ),
    peak_occupancy_percentage=(
        "predicted_occupancy_percentage", "max"
    ),
    minimum_remaining_capacity=(
        "remaining_capacity", "min"
    )
).reset_index()

summary["average_predicted_demand"] = (
    summary["average_predicted_demand"].round(2)
)

summary["risk_level"] = (
    summary["peak_occupancy_percentage"]
    .apply(classify_risk)
)

summary = summary.sort_values(
    "peak_occupancy_percentage",
    ascending=False
)

summary.to_csv(
    DATA / "department_risk_summary.csv",
    index=False
)

# Stress scenario analysis
# These are hypothetical scenarios, not actual forecasts

scenarios = []

for multiplier in [1.25, 1.5, 2.0, 3.0, 4.0]:

    scenario = risk[[
        "forecast_date",
        "department_id",
        "department_name",
        "total_beds",
        "predicted_bed_demand"
    ]].copy()

    scenario["scenario"] = (
        f"{int((multiplier - 1) * 100)}% demand increase"
    )

    scenario["demand_multiplier"] = multiplier

    scenario["scenario_bed_demand"] = np.ceil(
        scenario["predicted_bed_demand"] * multiplier
    ).astype(int)

    scenario["scenario_occupancy_percentage"] = (
        scenario["scenario_bed_demand"] /
        scenario["total_beds"] * 100
    ).round(2)

    scenario["risk_level"] = (
        scenario["scenario_occupancy_percentage"]
        .apply(classify_risk)
    )

    scenario["additional_beds_required"] = (
        scenario["scenario_bed_demand"] -
        scenario["total_beds"]
    ).clip(lower=0)

    scenario["recommended_action"] = (
        scenario["risk_level"].map(recommendations)
    )

    scenario["scenario_type"] = "Hypothetical stress test"

    scenarios.append(scenario)

stress = pd.concat(
    scenarios,
    ignore_index=True
)

stress.to_csv(
    DATA / "department_stress_scenarios.csv",
    index=False
)

# Validate risk classification boundaries

checks = {
    "forecast_records_56": len(risk) == 56,
    "eight_departments":
        risk["department_id"].nunique() == 8,
    "seven_forecast_days":
        risk["forecast_date"].nunique() == 7,
    "positive_capacity":
        bool((risk["total_beds"] > 0).all()),
    "normal_boundary":
        classify_risk(59.99) == "Normal",
    "moderate_boundary":
        classify_risk(60) == "Moderate",
    "high_boundary":
        classify_risk(75) == "High",
    "critical_boundary":
        classify_risk(90) == "Critical",
    "overload_boundary":
        classify_risk(100) == "Overloaded",
    "stress_records_280":
        len(stress) == 280
}

report = {
    "method": "ML forecast-based capacity risk assessment",
    "historical_records": len(history),
    "historical_high_occupancy_records": int(
        (history["estimated_occupancy_rate"] >= 75).sum()
    ),
    "forecast_records": len(risk),
    "stress_scenario_records": len(stress),
    "forecast_risk_distribution":
        risk["overload_risk"].value_counts().to_dict(),
    "stress_risk_distribution":
        stress["risk_level"].value_counts().to_dict(),
    "validation_checks": checks,
    "all_checks_passed": all(checks.values()),
    "limitation": (
        "No historical high occupancy events. "
        "Risk thresholds are demonstration assumptions. "
        "Stress scenarios are hypothetical and do not "
        "establish predictive accuracy."
    )
}

with open(
    DOCS / "department_overload_evaluation.json", "w"
) as file:
    json.dump(report, file, indent=4)

print("=" * 60)
print("MEDIPULSE 360 - DEPARTMENT OVERLOAD PREDICTION")
print("=" * 60)

print("\nDEPARTMENT RISK SUMMARY")

print(summary[[
    "department_name",
    "total_beds",
    "peak_predicted_demand",
    "peak_occupancy_percentage",
    "risk_level"
]].to_string(index=False))

print("\nFORECAST RISK DISTRIBUTION")
print(risk["overload_risk"].value_counts())

print("\nHYPOTHETICAL STRESS SCENARIO RESULTS")

print(pd.crosstab(
    stress["scenario"],
    stress["risk_level"]
))

print("\nVALIDATION CHECKS")

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print("\nForecast records:", len(risk))
print("Stress scenario records:", len(stress))
print("Validation checks passed:", sum(checks.values()))
print("Total validation checks:", len(checks))

print("\nAll output files saved successfully")

print("=" * 60)
print("DEPARTMENT OVERLOAD ANALYSIS COMPLETED")
print("=" * 60)