# MediPulse 360

### Healthcare Intelligence and Hospital Operations Analytics Platform

MediPulse 360 is an end-to-end healthcare analytics platform that
combines data engineering, data warehousing, real-time event processing,
machine learning, automated alerts and interactive dashboards.

## Live Application

https://medipulse-360.onrender.com

The application requires authorized login credentials.
All healthcare records are synthetic and intended for demonstration.

## Business Objectives

- Monitor hospital operations and patient activity.
- Analyze bed occupancy and department capacity.
- Monitor emergency waiting times.
- Evaluate doctor utilization.
- Track laboratory turnaround and SLA breaches.
- Identify pharmacy stockout risks.
- Forecast hospital resource demand.
- Automate operational risk alerts.
- Monitor data quality and pipeline reliability.

## Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python, JavaScript, SQL |
| Data processing | Pandas, NumPy |
| Data warehouse | Google BigQuery |
| Warehouse transformation | dbt |
| Data orchestration | Apache Airflow |
| Event streaming | Apache Kafka |
| Stream processing | PySpark Structured Streaming |
| Machine learning | Scikit-learn |
| Backend | FastAPI, Uvicorn |
| Frontend | React, Vite |
| Authentication | JWT, Argon2, RBAC |
| Operational database | SQLite |
| Notification | SMTP email |
| Containerization | Docker, Docker Compose |
| Version control | Git, GitHub |
| CI/CD | GitHub Actions, Render |
| Cloud hosting | Render, Google Cloud |

## Application Modules

1. Executive Overview
2. Live Patient Flow
3. Department Performance
4. Bed and Ward Monitor
5. Patient 360
6. Predictive Analytics
7. Alert Management
8. Data Quality

## Dataset Overview

| Metric | Value |
|---|---:|
| Hospital visits | 20,000 |
| Departments | 8 |
| Hospital beds | 300 |
| Doctors | 80 |
| Laboratory records | 12,000 |
| Medicine categories/records monitored | 15 |
| Dimension tables | 7 |
| Fact tables | 4 |
| Core KPI views | 8 |
| dbt models | 20 |
| dbt data-quality tests | 29 |

## Core KPIs

- Bed Occupancy Rate
- Emergency Waiting Time
- Average Length of Stay
- Doctor Utilization
- Laboratory Turnaround Time
- Pharmacy Stockout Risk
- Department Load
- 30-Day Readmission Rate

## System Architecture

The platform combines batch processing, event streaming,
predictive analytics and a secured application layer.

See [System Architecture](docs/architecture.md).

## Data Warehouse

The platform uses Bronze, Silver and Gold data layers in BigQuery.
The dbt_gold dataset contains dbt-managed analytical models.

See:

- [Warehouse Design and ERD](docs/warehouse_design.md)
- [Data Dictionary](docs/data_dictionary.csv)
- [SQL Definitions](sql/)
- [dbt Project](warehouse/dbt/)

## Real-Time Streaming

Kafka supports four hospital event topics:

- admissions
- discharges
- emergency_arrivals
- bed_status_changes

Spark Structured Streaming processes incoming events, validates
records, handles duplicates and publishes operational snapshots.

Real-time streaming is demonstrated in the local environment.

## Machine Learning

The project includes four predictive analytics modules:

- Bed demand forecasting
- Emergency waiting prediction
- Department overload prediction
- Pharmacy anomaly detection

Model evaluation reports are available in the docs directory.

The models are experimental and are not intended for clinical use.

## Automation

The alert engine evaluates hospital operational risk rules.
Alerts can be acknowledged and resolved, with audit records
maintained in the operational database.

SMTP email notification delivery was demonstrated successfully.
Automatic email delivery is disabled after demonstration.

## Project Structure

| Directory | Purpose |
|---|---|
| data_generation | Synthetic hospital data generation |
| ingestion | Data cleaning, correction and warehouse uploads |
| warehouse | Warehouse recovery and dbt transformation |
| sql | Dimensions, facts, KPI views and dashboard SQL |
| kafka | Hospital event streaming |
| pyspark | Structured streaming processing |
| orchestration | Airflow DAGs and Docker configuration |
| ml_models | Predictive analytics and model evaluation |
| automation | Alert management and notifications |
| backend | FastAPI application and authentication |
| frontend | React dashboard |
| deployment | Cloud Docker image and startup configuration |
| tests | Functional, security and data-quality tests |
| docs | Architecture, documentation and validation reports |
| .github/workflows | Continuous integration workflow |

Generated data, local databases, credentials and runtime files
are excluded from source control.

## Local Application Deployment

Prerequisites:

- Docker Desktop
- Google Cloud credentials configured locally
- Generated project datasets and model outputs
- Access to the configured BigQuery project

Start the application:

```bash
docker compose -f docker-compose.app.yml up -d --build
```

Local application URL:

http://localhost:8081

Start Airflow:

```bash
docker compose -f orchestration/docker-compose.yml up -d
```

Local Airflow URL:

http://localhost:8080

## Cloud Deployment

The cloud application combines React and FastAPI in a single
Docker image deployed on Render.

Dockerfile:

deployment/Dockerfile

Health check endpoint:

/healthz

Required runtime configuration:

- MEDIPULSE_JWT_SECRET
- MEDIPULSE_ADMIN_PASSWORD
- GOOGLE_APPLICATION_CREDENTIALS

Google Cloud credentials are supplied securely through a
Render secret file, not through GitHub or the Docker image.

## CI/CD Pipeline

GitHub Actions performs three validation jobs:

1. Python Backend Validation
2. React Frontend Validation
3. Cloud Deployment Validation

Successful CI checks trigger automatic deployment to Render.

## Verified Results

| Validation | Result |
|---|---|
| dbt models | 20/20 passed |
| dbt data-quality tests | 29/29 passed |
| Airflow pipeline | 13/13 tasks succeeded |
| Streaming validation | 10/10 checks passed |
| Email notification demonstration | 5/5 delivered |
| Cloud authenticated API checks | 8/8 passed |
| GitHub Actions validation | 3/3 jobs passed |
| Render automatic deployment | Successful |
| Warehouse backup verification | 67 objects verified |

Supporting validation reports are available in the docs directory.

## Security

- JWT-based authentication
- Argon2 password hashing
- Role-based access control
- Least-privilege BigQuery service account
- Runtime environment variables and secret files
- Synthetic healthcare records
- Alert lifecycle audit records

## Backup and Recovery

The BigQuery warehouse backup contains 38 tables and 29 views,
with 329,285 records preserved at the time of verification.

The recovery utility is available at:

warehouse/restore_bigquery_backup.py

Recovery defaults to a dry run and supports restoring missing
warehouse objects without replacing existing objects.

## Deployment Cost and Limitations

The implemented demonstration uses a zero-cost hybrid architecture.

| Component | Hosting |
|---|---|
| BigQuery | Sandbox |
| Web application | Render Free |
| Airflow, Kafka and Spark | Local machine |
| Machine learning training | Local machine |

Estimated hosting cost: USD 0 per month within applicable free limits.

Render may experience cold-start delays. Cloud SQLite data is
ephemeral, and the BigQuery Sandbox has object expiration limits.
The deployed application operates in snapshot mode, while live
streaming and scheduled orchestration are demonstrated locally.

This is not a production healthcare deployment.

## Author

Prathibha Chilukuri

## Project Status

Implemented healthcare analytics demonstration with validated data
pipelines, cloud application deployment and automated CI/CD.
