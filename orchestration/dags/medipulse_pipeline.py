import json
import hashlib
import os
import subprocess
import urllib.request

from pathlib import Path
from datetime import datetime, timedelta, timezone

from airflow import DAG
from airflow.exceptions import AirflowException
from airflow.operators.python import PythonOperator


ROOT = Path("/project")
RUNTIME = ROOT / "orchestration" / "runtime"

PYTHON = "/opt/airflow/medipulse-venv/bin/python"
DBT = "/opt/airflow/medipulse-venv/bin/dbt"

RUNTIME.mkdir(parents=True, exist_ok=True)

TABLES = [
    "appointments",
    "beds",
    "departments",
    "doctors",
    "emergency_events",
    "labs",
    "medicines",
    "patients",
    "pharmacy",
    "shifts",
    "staff",
    "visits",
    "wards"
]


def run_command(command, expected=None):

    result = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    print(result.stdout)

    if result.returncode != 0:
        raise AirflowException(
            f"Command failed with code {result.returncode}"
        )

    if expected and expected not in result.stdout:
        raise AirflowException(
            f"Required validation result missing: {expected}"
        )


def run_script(script, expected=None):

    run_command(
        [PYTHON, str(ROOT / script)],
        expected
    )


def write_run_log(context, status):

    task = context.get("task_instance")

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dag_id": task.dag_id if task else None,
        "task_id": task.task_id if task else None,
        "run_id": task.run_id if task else None,
        "attempt": task.try_number if task else None,
        "status": status
    }

    with open(
        RUNTIME / "pipeline_run_log.jsonl",
        "a",
        encoding="utf-8"
    ) as file:
        file.write(json.dumps(record) + "\n")

    return record


def on_success(context):
    write_run_log(context, "SUCCESS")


def on_retry(context):
    write_run_log(context, "RETRY")


def on_failure(context):

    record = write_run_log(context, "FAILED")

    with open(
        RUNTIME / "pipeline_failures.jsonl",
        "a",
        encoding="utf-8"
    ) as file:
        file.write(json.dumps(record) + "\n")

    webhook = os.environ.get(
        "MEDIPULSE_PIPELINE_WEBHOOK_URL"
    )

    if webhook:

        payload = {
            "text": (
                "MediPulse 360 pipeline failure: "
                + str(record["task_id"])
            )
        }

        try:

            request = urllib.request.Request(
                webhook,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json"
                },
                method="POST"
            )

            with urllib.request.urlopen(
                request, timeout=15
            ):
                pass

        except Exception:
            print("Failure notification delivery unsuccessful")


def validate_bronze():

    bronze = ROOT / "data" / "bronze"

    missing = [
        table for table in TABLES
        if not (bronze / f"{table}.csv").exists()
    ]

    if missing:
        raise AirflowException(
            f"Missing Bronze datasets: {missing}"
        )

    run_script("tests/validate_data.py")

    fingerprints = {
        table: hashlib.sha256(
            (bronze / f"{table}.csv").read_bytes()
        ).hexdigest()
        for table in TABLES
    }

    fingerprint_file = (
        RUNTIME / "bronze_fingerprint.json"
    )

    if fingerprint_file.exists():

        previous = json.loads(
            fingerprint_file.read_text(
                encoding="utf-8"
            )
        )

        if previous != fingerprints:
            raise AirflowException(
                "Bronze data changed. A controlled warehouse "
                "refresh is required before continuing."
            )

    else:

        fingerprint_file.write_text(
            json.dumps(fingerprints, indent=2),
            encoding="utf-8"
        )


def prepare_silver():

    silver = ROOT / "data" / "silver"

    required = TABLES + [
        "bed_occupancy_history"
    ]

    if all(
        (silver / f"{table}.csv").exists()
        for table in required
    ):

        print(
            "Existing Silver datasets preserved."
        )

        return

    run_script("ingestion/clean_data.py")
    run_script("ingestion/correct_data_consistency.py")
    run_script("ingestion/generate_bed_history.py")


def validate_silver():

    run_script(
        "tests/business_validation.py",
        "ALL IMPLEMENTED BUSINESS CHECKS PASSED"
    )

    run_script(
        "tests/check_data_consistency.py",
        "ALL CONSISTENCY CHECKS PASSED"
    )


def upload_warehouse():

    run_script(
        "ingestion/upload_to_bigquery.py",
        "ALL TABLES VERIFIED SUCCESSFULLY"
    )


def build_dbt():

    run_command([
        DBT,
        "--log-path",
        str(RUNTIME / "dbt_logs"),
        "build",
        "--target-path",
        str(RUNTIME / "dbt_target"),
        "--project-dir",
        str(ROOT / "warehouse" / "dbt"),
        "--profiles-dir",
        str(ROOT / "warehouse" / "dbt")
    ])


default_args = {
    "owner": "medipulse360",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "execution_timeout": timedelta(minutes=20),
    "on_success_callback": on_success,
    "on_retry_callback": on_retry,
    "on_failure_callback": on_failure
}


with DAG(
    dag_id="medipulse_daily_pipeline",
    description="MediPulse 360 hospital analytics pipeline",
    start_date=datetime(
        2026, 12, 9,
        tzinfo=timezone.utc
    ),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["medipulse", "healthcare", "analytics"]
) as dag:

    bronze = PythonOperator(
        task_id="validate_bronze",
        python_callable=validate_bronze
    )

    silver = PythonOperator(
        task_id="prepare_silver",
        python_callable=prepare_silver
    )

    quality = PythonOperator(
        task_id="validate_silver",
        python_callable=validate_silver
    )

    warehouse = PythonOperator(
        task_id="upload_warehouse",
        python_callable=upload_warehouse
    )

    dbt_build = PythonOperator(
        task_id="build_dbt_models",
        python_callable=build_dbt
    )

    ml_preparation = PythonOperator(
        task_id="prepare_ml_data",
        python_callable=run_script,
        op_args=["ml_models/prepare_ml_data.py"]
    )

    bed_forecast = PythonOperator(
        task_id="forecast_bed_demand",
        python_callable=run_script,
        op_args=["ml_models/bed_demand_forecast.py"]
    )

    emergency = PythonOperator(
        task_id="predict_emergency_waiting",
        python_callable=run_script,
        op_args=[
            "ml_models/emergency_waiting_prediction.py"
        ]
    )

    improve_emergency = PythonOperator(
        task_id="improve_emergency_model",
        python_callable=run_script,
        op_args=[
            "ml_models/improve_emergency_model.py"
        ]
    )

    overload = PythonOperator(
        task_id="predict_department_overload",
        python_callable=run_script,
        op_args=[
            "ml_models/department_overload_prediction.py"
        ]
    )

    pharmacy = PythonOperator(
        task_id="detect_pharmacy_anomalies",
        python_callable=run_script,
        op_args=[
            "ml_models/pharmacy_anomaly_detection.py"
        ]
    )

    alerts = PythonOperator(
        task_id="evaluate_automated_alerts",
        python_callable=run_script,
        op_args=["automation/alert_engine.py"]
    )

    notifications = PythonOperator(
        task_id="process_notifications",
        python_callable=run_script,
        op_args=["automation/notification_engine.py"]
    )

    (
        bronze
        >> silver
        >> quality
        >> warehouse
        >> dbt_build
        >> ml_preparation
        >> bed_forecast
        >> emergency
        >> improve_emergency
        >> overload
        >> pharmacy
        >> alerts
        >> notifications
    )