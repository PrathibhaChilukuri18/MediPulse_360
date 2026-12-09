from fastapi import Depends
from backend.auth import require_roles

import logging

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

BASE = Path(__file__).resolve().parents[1]

LOG_DIR = BASE / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "backend.log"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("medipulse")

app = FastAPI(
    title="MediPulse 360 API",
    description=(
        "Healthcare Operations Intelligence "
        "and Predictive Analytics Platform"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


@app.get("/", tags=["System"])
def root():

    return {
        "application": "MediPulse 360",
        "version": "1.0.0",
        "status": "Running",
        "documentation": "/docs"
    }


@app.get("/health", tags=["System"])
def health_check():

    logger.info("Health check requested")

    return {
        "status": "Healthy",
        "service": "MediPulse 360 Backend",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }
from fastapi import HTTPException
from backend.bigquery_service import execute_query


@app.get("/dashboard", dependencies=[Depends(require_roles('Hospital Administrator', 'Operations Manager', 'Data Analyst'))], tags=["Executive Dashboard"])
def get_dashboard():

    try:

        query = """
            SELECT *
            FROM `medipulse-360.gold.executive_dashboard`
        """

        results = execute_query(query)

        if not results:
            raise HTTPException(
                status_code=404,
                detail="Dashboard data not available"
            )

        logger.info("Executive dashboard retrieved successfully")

        return {
            "status": "success",
            "data": results[0],
            "source": "BigQuery Gold Layer",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Dashboard retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Dashboard data temporarily unavailable"
        )
from google.cloud import bigquery
from fastapi import Path as APIPath


@app.get("/patient/{patient_id}", dependencies=[Depends(require_roles('Hospital Administrator', 'Doctor'))], tags=["Patient 360"])
def get_patient(
    patient_id: str = APIPath(
        ...,
        pattern=r"^P[0-9]{5}$"
    )
):

    try:

        parameters = [
            bigquery.ScalarQueryParameter(
                "patient_id",
                "STRING",
                patient_id
            )
        ]

        patient_query = """
            SELECT *
            FROM `medipulse-360.gold.dim_patient`
            WHERE patient_id = @patient_id
        """

        patient = execute_query(
            patient_query,
            parameters
        )

        if not patient:

            raise HTTPException(
                status_code=404,
                detail="Patient not found"
            )

        visits_query = """
            SELECT *
            FROM `medipulse-360.gold.fact_visit`
            WHERE patient_id = @patient_id
            ORDER BY arrival_time DESC
        """

        appointments_query = """
            SELECT
                a.appointment_id,
                a.doctor_id,
                d.doctor_name,
                a.department_id,
                a.scheduled_time,
                a.status,
                a.consultation_start,
                a.consultation_end
            FROM `medipulse-360.silver.appointments` a
            LEFT JOIN `medipulse-360.gold.dim_doctor` d
                ON a.doctor_id = d.doctor_id
            WHERE a.patient_id = @patient_id
            ORDER BY a.scheduled_time DESC
        """

        labs_query = """
            SELECT l.*
            FROM `medipulse-360.gold.fact_lab` l
            JOIN `medipulse-360.gold.fact_visit` v
                ON l.visit_id = v.visit_id
            WHERE v.patient_id = @patient_id
            ORDER BY l.ordered_at DESC
        """

        pharmacy_query = """
            SELECT
                p.*,
                m.medicine_name
            FROM `medipulse-360.gold.fact_pharmacy` p
            JOIN `medipulse-360.gold.fact_visit` v
                ON p.visit_id = v.visit_id
            LEFT JOIN `medipulse-360.gold.dim_medicine` m
                ON p.medicine_id = m.medicine_id
            WHERE v.patient_id = @patient_id
            ORDER BY p.issued_at DESC
        """

        visits = execute_query(
            visits_query, parameters
        )

        appointments = execute_query(
            appointments_query, parameters
        )

        labs = execute_query(
            labs_query, parameters
        )

        pharmacy = execute_query(
            pharmacy_query, parameters
        )

        return {
            "status": "success",
            "patient": patient[0],
            "summary": {
                "total_visits": len(visits),
                "total_appointments": len(appointments),
                "total_lab_tests": len(labs),
                "total_prescriptions": len(pharmacy),
                "inpatient_visits": sum(
                    v["visit_type"] == "Inpatient"
                    for v in visits
                ),
                "outpatient_visits": sum(
                    v["visit_type"] == "Outpatient"
                    for v in visits
                )
            },
            "visits": visits,
            "appointments": appointments,
            "laboratory_tests": labs,
            "pharmacy_records": pharmacy,
            "source": "BigQuery Warehouse",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Patient data retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Patient data temporarily unavailable"
        )
@app.get("/departments", dependencies=[Depends(require_roles('Hospital Administrator', 'Doctor', 'Operations Manager', 'Laboratory Manager', 'Data Analyst'))], tags=["Department Performance"])
def get_departments():

    try:

        query = """
            WITH lab_performance AS (
                SELECT
                    v.department_id,
                    COUNT(*) AS total_lab_tests,
                    COUNTIF(
                        l.sla_status = 'Breached'
                    ) AS lab_sla_breaches,
                    ROUND(
                        AVG(l.turnaround_minutes), 2
                    ) AS avg_lab_turnaround_minutes
                FROM `medipulse-360.gold.fact_lab` l
                JOIN `medipulse-360.gold.fact_visit` v
                    ON l.visit_id = v.visit_id
                GROUP BY v.department_id
            ),

            doctor_performance AS (
                SELECT
                    department_id,
                    COUNT(*) AS total_doctors,
                    SUM(completed_appointments)
                        AS completed_appointments,
                    ROUND(
                        SAFE_DIVIDE(
                            SUM(consultation_minutes),
                            SUM(scheduled_minutes)
                        ) * 100, 2
                    ) AS doctor_utilization_percentage
                FROM `medipulse-360.gold.kpi_doctor_utilization`
                GROUP BY department_id
            )

            SELECT
                d.*,
                COALESCE(p.total_doctors, 0)
                    AS total_doctors,
                COALESCE(p.completed_appointments, 0)
                    AS completed_appointments,
                p.doctor_utilization_percentage,
                COALESCE(l.total_lab_tests, 0)
                    AS total_lab_tests,
                COALESCE(l.lab_sla_breaches, 0)
                    AS lab_sla_breaches,
                l.avg_lab_turnaround_minutes
            FROM `medipulse-360.gold.kpi_department_load` d
            LEFT JOIN lab_performance l
                ON d.department_id = l.department_id
            LEFT JOIN doctor_performance p
                ON d.department_id = p.department_id
            ORDER BY d.department_load_percentage DESC
        """

        departments = execute_query(query)

        logger.info(
            "Department performance retrieved successfully"
        )

        return {
            "status": "success",
            "total_departments": len(departments),
            "summary": {
                "total_visits": sum(
                    d["total_visits"]
                    for d in departments
                ),
                "total_beds": sum(
                    d["total_beds"]
                    for d in departments
                ),
                "occupied_beds": sum(
                    d["occupied_beds"]
                    for d in departments
                ),
                "total_doctors": sum(
                    d["total_doctors"]
                    for d in departments
                ),
                "high_load_departments": sum(
                    d["load_status"] == "High"
                    for d in departments
                ),
                "critical_load_departments": sum(
                    d["load_status"] == "Critical"
                    for d in departments
                )
            },
            "departments": departments,
            "source": "BigQuery Gold Layer",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception(
            "Department performance retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Department data temporarily unavailable"
        )

@app.get("/beds/live", dependencies=[Depends(require_roles('Hospital Administrator', 'Operations Manager'))], tags=["Bed and Ward Management"])
def get_live_beds():

    try:

        query = """
            SELECT
                b.bed_id,
                b.ward_id,
                w.ward_name,
                b.department_id,
                d.department_name,
                b.bed_type,
                b.status,
                b.visit_id,
                b.patient_id,
                b.occupied_since,
                b.released_at,
                b.snapshot_time
            FROM `medipulse-360.silver.beds` b
            LEFT JOIN `medipulse-360.gold.dim_ward` w
                ON b.ward_id = w.ward_id
            LEFT JOIN `medipulse-360.gold.dim_department` d
                ON b.department_id = d.department_id
            ORDER BY b.department_id, b.bed_id
        """

        import csv

        beds = None
        data_mode = "snapshot"
        live_stream_connected = False
        operational_snapshot_source = "BigQuery Silver Layer"
        exported_at = None
        latest_event_at = None

        try:

            if LIVE_EVENTS_FILE.exists():

                with open(LIVE_EVENTS_FILE, encoding="utf-8") as file:
                    snapshot = json.load(file)

                operational = snapshot.get("operational", {})

                if operational.get("status") == "success":

                    silver_dir = LIVE_EVENTS_FILE.parents[2] / "silver"

                    with open(
                        silver_dir / "wards.csv",
                        encoding="utf-8-sig",
                        newline=""
                    ) as file:

                        ward_names = {
                            row["ward_id"]: row["ward_name"]
                            for row in csv.DictReader(file)
                        }

                    with open(
                        silver_dir / "departments.csv",
                        encoding="utf-8-sig",
                        newline=""
                    ) as file:

                        department_names = {
                            row["department_id"]: row["department_name"]
                            for row in csv.DictReader(file)
                        }

                    live_beds = []

                    for item in operational["beds"]:

                        bed = {
                            key: item.get(key)
                            for key in [
                                "bed_id",
                                "ward_id",
                                "department_id",
                                "bed_type",
                                "status",
                                "visit_id",
                                "patient_id",
                                "occupied_since",
                                "released_at"
                            ]
                        }

                        bed["ward_name"] = ward_names.get(
                            bed["ward_id"], bed["ward_id"]
                        )

                        bed["department_name"] = department_names.get(
                            bed["department_id"], bed["department_id"]
                        )

                        bed["snapshot_time"] = operational["updated_at"]

                        live_beds.append(bed)

                    expected_total = operational["bed_summary"]["total_beds"]

                    if live_beds and len(live_beds) == expected_total:

                        exported_at = snapshot["exported_at"]
                        latest_event_at = operational.get("latest_event_at")

                        now = datetime.now(timezone.utc)

                        export_age = (
                            now - datetime.fromisoformat(
                                exported_at.replace("Z", "+00:00")
                            )
                        ).total_seconds()

                        event_age = (
                            (
                                now - datetime.fromisoformat(
                                    latest_event_at.replace("Z", "+00:00")
                                )
                            ).total_seconds()
                            if latest_event_at else float("inf")
                        )

                        live_stream_connected = (
                            0 <= export_age <= 120
                            and 0 <= event_age <= 120
                        )

                        beds = sorted(
                            live_beds,
                            key=lambda bed: (
                                bed["department_id"],
                                bed["bed_id"]
                            )
                        )

                        data_mode = "streaming_snapshot"
                        operational_snapshot_source = "Kafka and PySpark Silver Stream"

        except (OSError, ValueError, KeyError, TypeError):

            logger.warning(
                "Operational snapshot unavailable; using BigQuery fallback",
                exc_info=True
            )

        if beds is None:
            beds = execute_query(query)

        total = len(beds)

        occupied = sum(
            b["status"] == "Occupied"
            for b in beds
        )

        available = sum(
            b["status"] == "Available"
            for b in beds
        )

        maintenance = sum(
            b["status"] == "Maintenance"
            for b in beds
        )

        wards = {}

        for bed in beds:

            ward_id = bed["ward_id"]

            if ward_id not in wards:

                wards[ward_id] = {
                    "ward_id": ward_id,
                    "ward_name": bed["ward_name"],
                    "department_name": bed["department_name"],
                    "total_beds": 0,
                    "occupied_beds": 0,
                    "available_beds": 0,
                    "maintenance_beds": 0
                }

            ward = wards[ward_id]

            ward["total_beds"] += 1

            if bed["status"] == "Occupied":
                ward["occupied_beds"] += 1

            elif bed["status"] == "Available":
                ward["available_beds"] += 1

            elif bed["status"] == "Maintenance":
                ward["maintenance_beds"] += 1

        for ward in wards.values():

            ward["occupancy_percentage"] = round(
                ward["occupied_beds"] /
                ward["total_beds"] * 100,
                2
            )

        logger.info("Bed availability retrieved successfully")

        return {
            "status": "success",
            "data_mode": data_mode,
            "live_stream_connected": live_stream_connected,
            "summary": {
                "total_beds": total,
                "occupied_beds": occupied,
                "available_beds": available,
                "maintenance_beds": maintenance,
                "occupancy_percentage": round(
                    occupied / total * 100, 2
                ) if total else 0,
                "total_wards": len(wards)
            },
            "wards": list(wards.values()),
            "beds": beds,
            "source": operational_snapshot_source,
            "exported_at": exported_at,
            "latest_event_at": latest_event_at,
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception("Bed availability retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Bed data temporarily unavailable"
        )
import pandas as pd

ML_DIR = BASE / "data" / "gold" / "ml"


def read_ml_records(filename):

    dataframe = pd.read_csv(ML_DIR / filename)

    return dataframe.astype(object).where(
        pd.notna(dataframe), None
    ).to_dict(orient="records")


@app.get("/forecasts", dependencies=[Depends(require_roles('Hospital Administrator', 'Operations Manager', 'Data Analyst'))], tags=["Predictive Analytics"])
def get_forecasts():

    try:

        bed_forecast = read_ml_records(
            "bed_demand_forecast.csv"
        )

        emergency_forecast = read_ml_records(
            "emergency_waiting_forecast.csv"
        )

        department_forecast = read_ml_records(
            "department_overload_forecast.csv"
        )

        department_summary = read_ml_records(
            "department_risk_summary.csv"
        )

        pharmacy_anomalies = read_ml_records(
            "pharmacy_anomaly_latest.csv"
        )

        daily_demand = {}

        for row in bed_forecast:

            date = row["forecast_date"]

            if date not in daily_demand:

                daily_demand[date] = {
                    "forecast_date": date,
                    "predicted_bed_demand": 0,
                    "total_beds": 0
                }

            daily_demand[date][
                "predicted_bed_demand"
            ] += row["predicted_bed_demand"]

            daily_demand[date][
                "total_beds"
            ] += row["total_beds"]

        for day in daily_demand.values():

            day["predicted_occupancy_percentage"] = round(
                day["predicted_bed_demand"] /
                day["total_beds"] * 100,
                2
            ) if day["total_beds"] else None

        logger.info(
            "ML forecasts retrieved successfully"
        )

        return {
            "status": "success",
            "data_mode": "saved_model_outputs",
            "summary": {
                "forecast_days": len(daily_demand),
                "bed_forecast_records": len(bed_forecast),
                "departments_monitored": len(
                    department_summary
                ),
                "medicines_monitored": len(
                    pharmacy_anomalies
                ),
                "high_risk_departments": sum(
                    row["risk_level"] in [
                        "High", "Critical", "Overloaded"
                    ]
                    for row in department_summary
                )
            },
            "daily_bed_demand": sorted(
                daily_demand.values(),
                key=lambda row: row["forecast_date"]
            ),
            "bed_demand_forecast": bed_forecast,
            "emergency_waiting_forecast": emergency_forecast,
            "department_overload_forecast": department_forecast,
            "department_risk_summary": department_summary,
            "pharmacy_anomalies": pharmacy_anomalies,
            "model_status": "Experimental",
            "source": "MediPulse 360 ML Models",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception("ML forecast retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Forecast data temporarily unavailable"
        )

from automation.alert_database import get_connection
from typing import Literal
from fastapi import Query


@app.get("/alerts", dependencies=[Depends(require_roles('Hospital Administrator'))], tags=["Alert Management"])
def get_alerts(
    severity: Literal["All", "Warning", "Critical"] = "All",
    status: Literal[
        "All", "Open", "Acknowledged", "Resolved"
    ] = "All",
    limit: int = Query(100, ge=1, le=500)
):

    connection = None

    try:

        connection = get_connection()

        conditions = ["is_test = 0"]
        parameters = []

        if severity != "All":

            conditions.append("severity = ?")
            parameters.append(severity)

        if status != "All":

            conditions.append("status = ?")
            parameters.append(status)

        where_clause = " AND ".join(conditions)

        query = f"""
            SELECT *
            FROM alerts
            WHERE {where_clause}
            ORDER BY
                CASE severity
                    WHEN 'Critical' THEN 1
                    ELSE 2
                END,
                created_at DESC
            LIMIT ?
        """

        alerts = [
            dict(row)
            for row in connection.execute(
                query,
                parameters + [limit]
            ).fetchall()
        ]

        summary = dict(connection.execute("""
            SELECT
                COUNT(*) AS total_alerts,

                COUNT(CASE WHEN severity = 'Critical'
                    THEN 1 END) AS critical_alerts,

                COUNT(CASE WHEN severity = 'Warning'
                    THEN 1 END) AS warning_alerts,

                COUNT(CASE WHEN status = 'Open'
                    THEN 1 END) AS open_alerts,

                COUNT(CASE WHEN status = 'Acknowledged'
                    THEN 1 END) AS acknowledged_alerts,

                COUNT(CASE WHEN status = 'Resolved'
                    THEN 1 END) AS resolved_alerts

            FROM alerts
            WHERE is_test = 0
        """).fetchone())

        notifications = [
            dict(row)
            for row in connection.execute("""
                SELECT n.*
                FROM notifications n
                JOIN alerts a
                    ON n.alert_id = a.alert_id
                WHERE a.is_test = 0
                ORDER BY n.created_at DESC
                LIMIT 100
            """).fetchall()
        ]

        audit_history = [
            dict(row)
            for row in connection.execute("""
                SELECT h.*
                FROM alert_audit h
                JOIN alerts a
                    ON h.alert_id = a.alert_id
                WHERE a.is_test = 0
                ORDER BY h.audit_id DESC
                LIMIT 100
            """).fetchall()
        ]

        logger.info("Alerts retrieved successfully")

        return {
            "status": "success",
            "summary": summary,
            "filters": {
                "severity": severity,
                "status": status,
                "limit": limit
            },
            "returned_alerts": len(alerts),
            "alerts": alerts,
            "notifications": notifications,
            "audit_history": audit_history,
            "source": "MediPulse 360 Alert Database",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception("Alert retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Alert data temporarily unavailable"
        )

    finally:

        if connection is not None:
            connection.close()

from pydantic import BaseModel, Field


class AcknowledgeRequest(BaseModel):

    acknowledged_by: str = Field(
        ...,
        min_length=3,
        max_length=100
    )


@app.post(
    "/alerts/{alert_id}/acknowledge", dependencies=[Depends(require_roles('Hospital Administrator'))],
    tags=["Alert Management"]
)
def acknowledge_alert(
    alert_id: str,
    request: AcknowledgeRequest,
    current_user: dict = Depends(
        require_roles("Hospital Administrator")
    )
):

    connection = None

    try:

        user = current_user["username"]

        if len(user) < 3:

            raise HTTPException(
                status_code=422,
                detail="Invalid user name"
            )

        connection = get_connection()

        connection.execute("BEGIN IMMEDIATE")

        alert = connection.execute("""
            SELECT *
            FROM alerts
            WHERE alert_id = ?
            AND is_test = 0
        """, (alert_id,)).fetchone()

        if not alert:

            raise HTTPException(
                status_code=404,
                detail="Alert not found"
            )

        if alert["status"] != "Open":

            raise HTTPException(
                status_code=409,
                detail="Only open alerts can be acknowledged"
            )

        now = datetime.now(
            timezone.utc
        ).isoformat()

        connection.execute("""
            UPDATE alerts
            SET status = 'Acknowledged',
                acknowledged_at = ?,
                acknowledged_by = ?,
                updated_at = ?
            WHERE alert_id = ?
        """, (
            now,
            user,
            now,
            alert_id
        ))

        connection.execute("""
            INSERT INTO alert_audit (
                alert_id,
                action,
                performed_by,
                previous_status,
                new_status,
                details,
                action_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            alert_id,
            "Acknowledged",
            user,
            "Open",
            "Acknowledged",
            "Alert acknowledged through FastAPI",
            now
        ))

        connection.commit()

        logger.info(
            "Alert acknowledged: %s",
            alert_id
        )

        return {
            "status": "success",
            "message": "Alert acknowledged successfully",
            "alert_id": alert_id,
            "previous_status": "Open",
            "new_status": "Acknowledged",
            "acknowledged_by": user,
            "acknowledged_at": now
        }

    except HTTPException:

        if connection is not None:
            connection.rollback()

        raise

    except Exception:

        if connection is not None:
            connection.rollback()

        logger.exception(
            "Alert acknowledgement failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Alert acknowledgement temporarily unavailable"
        )

    finally:

        if connection is not None:
            connection.close()

import json

LIVE_EVENTS_FILE = (
    BASE / "data" / "streaming" /
    "api" / "live_events.json"
)


@app.get(
    "/events/live",
    dependencies=[
        Depends(
            require_roles(
                "Hospital Administrator",
                "Operations Manager"
            )
        )
    ],
    tags=["Live Patient Flow"]
)
def get_live_events(
    event_type: Literal[
        "All",
        "emergency_arrival",
        "admission",
        "discharge",
        "bed_status_change"
    ] = "All",
    limit: int = Query(100, ge=1, le=500)
):

    try:

        import os

        snapshot_path = os.getenv("MEDIPULSE_EVENT_SNAPSHOT")

        event_file = (
            Path(snapshot_path)
            if snapshot_path
            else LIVE_EVENTS_FILE
        )

        if not event_file.exists():

            raise HTTPException(
                status_code=503,
                detail="Streaming data not available"
            )

        with open(
            event_file,
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        exported_at = datetime.fromisoformat(
            data["exported_at"]
        )

        data_age_seconds = max(
            0,
            (
                datetime.now(timezone.utc) - exported_at
            ).total_seconds()
        )

        stream_connected = not snapshot_path and data_age_seconds <= 90

        events = data["events"]

        if event_type != "All":

            events = [
                event for event in events
                if event["event_type"] == event_type
            ]

        events = events[:limit]

        logger.info(
            "Streaming events retrieved successfully"
        )

        return {
            "status": "success",
            "data_mode": (
                "live" if stream_connected
                else "stale_snapshot"
            ),
            "live_stream_connected": stream_connected,
            "data_age_seconds": round(
                data_age_seconds, 2
            ),
            "summary": data["summary"],
            "operational": {
                "status": data.get("operational", {}).get(
                    "status", "waiting"
                ),
                "bed_summary": data.get("operational", {}).get(
                    "bed_summary"
                ),
                "emergency_summary": data.get("operational", {}).get(
                    "emergency_summary"
                ),
                "updated_at": data.get("operational", {}).get(
                    "updated_at"
                ),
                "latest_event_at": data.get("operational", {}).get(
                    "latest_event_at"
                )
            },
            "filters": {
                "event_type": event_type,
                "limit": limit
            },
            "returned_events": len(events),
            "events": events,
            "source": data["source"],
            "exported_at": data["exported_at"],
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Streaming event retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Streaming events temporarily unavailable"
        )
@app.get("/risk", dependencies=[Depends(require_roles('Hospital Administrator', 'Operations Manager', 'Data Analyst'))], tags=["Risk Analytics"])
def get_risk():

    try:

        pharmacy_risks = execute_query("""
            SELECT *
            FROM `medipulse-360.gold.kpi_pharmacy_stockout`
            ORDER BY current_stock
        """)

        department_load = execute_query("""
            SELECT *
            FROM `medipulse-360.gold.kpi_department_load`
            ORDER BY department_load_percentage DESC
        """)

        emergency_waiting = execute_query("""
            SELECT *
            FROM `medipulse-360.gold.kpi_emergency_waiting`
        """)

        laboratory_risk = execute_query("""
            SELECT *
            FROM `medipulse-360.gold.kpi_lab_turnaround`
        """)

        readmission_risk = execute_query("""
            SELECT *
            FROM `medipulse-360.gold.kpi_readmission_rate`
        """)

        department_forecast = read_ml_records(
            "department_risk_summary.csv"
        )

        emergency_forecast = read_ml_records(
            "emergency_waiting_forecast.csv"
        )

        pharmacy_anomalies = read_ml_records(
            "pharmacy_anomaly_latest.csv"
        )

        high_risk_medicines = [
         row for row in pharmacy_risks
          if row["stockout_risk"] in [
        "High", "High Risk", "Stockout"
           ]
        ]

        high_load_departments = [
            row for row in department_load
            if row["load_status"] in [
                "High", "Critical"
            ]
        ]

        predicted_overload = [
            row for row in department_forecast
            if row["risk_level"] in [
                "High", "Critical", "Overloaded"
            ]
        ]

        high_risk_anomalies = [
            row for row in pharmacy_anomalies
            if row["risk_level"] == "High"
        ]

        logger.info(
            "Risk analytics retrieved successfully"
        )

        return {
            "status": "success",
            "summary": {
                "high_risk_medicines": len(
                    high_risk_medicines
                ),
                "high_load_departments": len(
                    high_load_departments
                ),
                "predicted_overload_departments": len(
                    predicted_overload
                ),
                "high_risk_pharmacy_anomalies": len(
                    high_risk_anomalies
                ),
                "emergency_waiting_breach_percentage":
                    emergency_waiting[0][
                        "waiting_breach_percentage"
                    ],
                "laboratory_sla_breach_percentage":
                    laboratory_risk[0][
                        "sla_breach_percentage"
                    ],
                "readmission_rate_percentage":
                    readmission_risk[0][
                        "readmission_rate_percentage"
                    ]
            },
            "operational_risks": {
                "pharmacy_stockout": pharmacy_risks,
                "department_load": department_load,
                "emergency_waiting": emergency_waiting,
                "laboratory_sla": laboratory_risk,
                "readmission": readmission_risk
            },
            "predictive_risks": {
                "department_overload": department_forecast,
                "emergency_waiting": emergency_forecast,
                "pharmacy_anomalies": pharmacy_anomalies
            },
            "data_mode": "snapshot_and_saved_forecasts",
            "model_status": "Experimental",
            "source": "BigQuery and ML Models",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception(
            "Risk analytics retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Risk analytics temporarily unavailable"
        )

DOCS_DIR = BASE / "docs"


def read_quality_report(filename):

    path = DOCS_DIR / filename

    if not path.exists():

        return {
            "available": False,
            "filename": filename,
            "data": None
        }

    if path.suffix == ".csv":

        dataframe = pd.read_csv(path)

        data = dataframe.astype(object).where(
            pd.notna(dataframe), None
        ).to_dict(orient="records")

    else:

        with open(path, encoding="utf-8") as file:

            data = json.load(file)

    return {
        "available": True,
        "filename": filename,
        "data": data,
        "updated_at": datetime.fromtimestamp(
            path.stat().st_mtime,
            timezone.utc
        ).isoformat()
    }


@app.get("/data-quality", dependencies=[Depends(require_roles('Hospital Administrator', 'Data Analyst'))], tags=["Data Quality"])
def get_data_quality():

    try:

        report_files = {
            "initial_validation":
                "data_validation_report.csv",

            "data_cleaning":
                "cleaning_report.csv",

            "business_validation":
                "business_validation_report.csv",

            "data_correction":
                "data_correction_report.csv",

            "final_consistency":
                "final_consistency_report.csv",

            "warehouse_upload":
                "bigquery_upload_report.csv",

            "streaming_validation":
                "streaming_validation_report.json",

            "alert_lifecycle":
                "alert_lifecycle_report.json",

            "data_dictionary":
                "data_dictionary.csv"
        }

        reports = {
            name: read_quality_report(filename)
            for name, filename in report_files.items()
        }

        available_reports = sum(
            report["available"]
            for report in reports.values()
        )

        missing_reports = [
            name
            for name, report in reports.items()
            if not report["available"]
        ]

        logger.info(
            "Data quality reports retrieved successfully"
        )

        return {
            "status": "success",
            "data_mode": "saved_validation_reports",
            "summary": {
                "total_reports": len(report_files),
                "available_reports": available_reports,
                "missing_reports": len(missing_reports),
                "report_availability_percentage": round(
                    available_reports /
                    len(report_files) * 100, 2
                )
            },
            "missing_report_names": missing_reports,
            "reports": reports,
            "source": "MediPulse 360 Validation Reports",
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except Exception:

        logger.exception(
            "Data quality report retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Data quality reports temporarily unavailable"
        )

from fastapi import Depends
from fastapi.security import OAuth2PasswordRequestForm

from backend.auth import (
    verify_password,
    create_access_token,
    get_current_user,
    require_roles,
    hash_password
)

from backend.user_database import get_user_connection

DUMMY_PASSWORD_HASH = hash_password(
    "unused-authentication-placeholder"
)


@app.post("/auth/login", tags=["Authentication"])
def login(
    form_data: OAuth2PasswordRequestForm = Depends()
):

    connection = get_user_connection()

    try:

        user = connection.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (
            form_data.username.strip().lower(),
        )).fetchone()

        stored_hash = (
            user["password_hash"]
            if user else DUMMY_PASSWORD_HASH
        )

        valid_password = verify_password(
            form_data.password,
            stored_hash
        )

        if (
            not user
            or not valid_password
            or not user["is_active"]
        ):

            logger.warning("Login attempt rejected")

            raise HTTPException(
                status_code=401,
                detail="Invalid username or password",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        token = create_access_token(
            user["username"],
            user["role"]
        )

        logger.info(
            "Successful login: %s",
            user["username"]
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 3600,
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"]
        }

    finally:

        connection.close()


@app.get("/auth/me", tags=["Authentication"])
def get_profile(
    user: dict = Depends(get_current_user)
):

    return {
        "status": "success",
        "username": user["username"],
        "role": user["role"]
    }

@app.get(
    "/pharmacy/risk",
    tags=["Department Access"]
)
def get_pharmacy_risk(
    user: dict = Depends(
        require_roles(
            "Hospital Administrator",
            "Pharmacy Manager"
        )
    )
):

    try:

        stock = execute_query(
            """
            SELECT *
            FROM `medipulse-360.gold.kpi_pharmacy_stockout`
            ORDER BY current_stock
            """
        )

        anomalies = read_ml_records(
            "pharmacy_anomaly_latest.csv"
        )

        return {
            "status": "success",
            "department": "Pharmacy",
            "total_medicines": len(stock),
            "stockout_risks": stock,
            "demand_anomalies": anomalies,
            "model_status": "Experimental"
        }

    except Exception:

        logger.exception("Pharmacy risk retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Pharmacy data unavailable"
        )


@app.get(
    "/laboratory/performance",
    tags=["Department Access"]
)
def get_laboratory_performance(
    user: dict = Depends(
        require_roles(
            "Hospital Administrator",
            "Laboratory Manager"
        )
    )
):

    try:

        summary = execute_query(
            """
            SELECT *
            FROM `medipulse-360.gold.kpi_lab_turnaround`
            """
        )

        test_performance = execute_query(
            """
            SELECT
                test_type,
                COUNT(*) AS total_tests,
                COUNTIF(
                    sla_status = 'Pending'
                ) AS pending_tests,
                COUNTIF(
                    sla_status = 'Breached'
                ) AS breached_tests,
                ROUND(
                    AVG(turnaround_minutes), 2
                ) AS avg_turnaround_minutes
            FROM `medipulse-360.gold.fact_lab`
            GROUP BY test_type
            ORDER BY breached_tests DESC
            """
        )

        return {
            "status": "success",
            "department": "Laboratory",
            "summary": summary[0] if summary else {},
            "test_performance": test_performance
        }

    except Exception:

        logger.exception(
            "Laboratory performance retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Laboratory data unavailable"
        )

@app.get(
    "/alerts/my-department",
    tags=["Department Access"]
)
def get_department_alerts(
    user: dict = Depends(
        require_roles(
            "Hospital Administrator",
            "Operations Manager",
            "Pharmacy Manager",
            "Laboratory Manager"
        )
    )
):

    role_mapping = {
        "Operations Manager": [
            "Bed Manager",
            "Emergency Manager",
            "Hospital Administrator"
        ],
        "Pharmacy Manager": [
            "Pharmacy Manager"
        ],
        "Laboratory Manager": [
            "Laboratory Manager"
        ]
    }

    connection = get_connection()

    try:

        query = """
            SELECT *
            FROM alerts
            WHERE is_test = 0
        """

        parameters = []

        if user["role"] != "Hospital Administrator":

            roles = role_mapping[user["role"]]

            placeholders = ",".join(
                "?" for _ in roles
            )

            query += (
                f" AND recipient_role IN ({placeholders})"
            )

            parameters.extend(roles)

        query += """
            ORDER BY
                CASE severity
                    WHEN 'Critical' THEN 1
                    ELSE 2
                END,
                created_at DESC
        """

        alerts = [
            dict(row)
            for row in connection.execute(
                query, parameters
            ).fetchall()
        ]

        return {
            "status": "success",
            "username": user["username"],
            "role": user["role"],
            "summary": {
                "total_alerts": len(alerts),
                "critical_alerts": sum(
                    a["severity"] == "Critical"
                    for a in alerts
                ),
                "warning_alerts": sum(
                    a["severity"] == "Warning"
                    for a in alerts
                ),
                "open_alerts": sum(
                    a["status"] == "Open"
                    for a in alerts
                )
            },
            "alerts": alerts
        }

    finally:

        connection.close()