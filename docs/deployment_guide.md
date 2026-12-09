# MediPulse 360 - Deployment and Maintenance Guide

## 1. Deployment Overview

MediPulse 360 uses a zero-cost hybrid deployment.

- Render hosts the React frontend and FastAPI backend.
- Google BigQuery Sandbox hosts the analytical warehouse.
- Docker Desktop hosts local application and orchestration services.
- Kafka, Spark and Airflow support local pipeline demonstrations.

## 2. Cloud Application

URL:

https://medipulse-360.onrender.com

Health endpoint:

https://medipulse-360.onrender.com/healthz

API documentation:

https://medipulse-360.onrender.com/api/docs

## 3. Render Configuration

| Setting | Value |
|---|---|
| Service type | Web Service |
| Runtime | Docker |
| Branch | main |
| Root directory | Repository root |
| Dockerfile | deployment/Dockerfile |
| Instance | Free |
| Health check | /healthz |
| Auto-deploy | After CI Checks Pass |

### Environment Variables

- MEDIPULSE_JWT_SECRET
- MEDIPULSE_ADMIN_PASSWORD
- GOOGLE_APPLICATION_CREDENTIALS

Google credentials are stored in a Render secret file:

/etc/secrets/render-bigquery.json

Never commit passwords, JWT secrets or service account keys
to source control.

## 4. Start the Local Application

Start Docker Desktop and open PowerShell in the project directory.

```powershell
docker compose -f docker-compose.app.yml up -d
```

Open:

http://localhost:8081

## 5. Start Airflow

```powershell
docker compose -f orchestration/docker-compose.yml up -d
```

Open:

http://localhost:8080

DAG:

medipulse_daily_pipeline

The pipeline includes ingestion, validation, BigQuery uploads, dbt,
machine learning, alert evaluation and notification processing.

The DAG is scheduled at 02:00 UTC.

## 6. Start Kafka

```powershell
docker compose up -d kafka
```

Streaming source files:

- kafka/event_simulator.py
- pyspark/stream_processor.py
- pyspark/operational_snapshot.py
- pyspark/export_live_events.py

Run the stream processor with the compatible Spark Kafka connector
configured, then run the event simulator and snapshot export.

The local streaming pipeline supports admissions, discharges,
emergency arrivals and bed status changes.

## 7. Monitoring and Logs

Verify running containers:

```powershell
docker ps
```

Inspect Airflow logs:

```powershell
docker logs --tail 50 medipulse-airflow
```

Check cloud health:

```powershell
Invoke-RestMethod "https://medipulse-360.onrender.com/healthz"
```

Cloud logs are available in the Render Dashboard.
Pipeline validation results are available in the docs directory.

## 8. Continuous Deployment

After making authorized project changes, stage and commit the
relevant files and push to GitHub.

GitHub Actions validates the backend, frontend and cloud Docker
image before Render automatically deploys successful commits.

## 9. BigQuery Backup and Recovery

A verified warehouse backup was created on December 9, 2026.

Backup contents:

- 38 tables
- 29 views
- 329,285 records
- Schema metadata and integrity checksums

Keep the backup outside the GitHub repository and retain a
second secure copy where possible.

### Check Recovery Options

```powershell
python warehouse/restore_bigquery_backup.py --help
```

### Dry Run

Set the backup variable to the location of the verified backup.

```powershell
$backup = "$env:USERPROFILE\Desktop\MediPulse_360_Backup\warehouse_20261209_153106"

python warehouse/restore_bigquery_backup.py --backup "$backup"
```

Review the dry-run report before applying any recovery.

### Restore Missing Objects

Only run this when the dry run identifies missing objects
and the backup integrity checks pass.

```powershell
python warehouse/restore_bigquery_backup.py --backup "$backup" --apply
```

The recovery utility is designed to preserve existing objects
and restore missing tables and views.

## 10. Warehouse Maintenance Schedule

The BigQuery Sandbox enforces object expiration.

Earliest recorded expiration dates:

| Dataset | Earliest Expiry |
|---|---|
| bronze | 05 February 2027 |
| silver | 05 February 2027 |
| gold | 05 February 2027 |
| dbt_gold | 07 February 2027 |

Begin checking the warehouse from 01 February 2027.

Continue checking regularly through the required demonstration
period in May and June 2027.

Do not delete existing warehouse objects to force restoration.
The recovery utility does not extend existing expiration dates.
Recovery may be required after objects expire.

## 11. Cost Management

Estimated monthly cloud hosting cost under the selected free
configuration: USD 0, subject to applicable service limits.

Google Cloud billing is disabled.

Verify billing status:

```powershell
gcloud billing projects describe medipulse-360
```

Do not enable paid billing or upgrade services unless required
and explicitly approved.

## 12. Shutdown Local Services

When the local demonstration is finished, stop the containers:

```powershell
docker compose -f docker-compose.app.yml stop
docker compose -f orchestration/docker-compose.yml stop
docker compose stop
```

Stopping local services does not stop the Render application.

## 13. Known Limitations

- Render Free instances may sleep during inactivity.
- Cloud SQLite storage is not persistent across restarts.
- BigQuery Sandbox objects have expiration limits.
- Cloud forecasts represent saved model outputs.
- Live streaming and Airflow orchestration run locally.
- Email notifications are disabled after demonstration.
- Full cloud deployment of Kafka, Spark and Airflow is outside
  the implemented zero-cost scope.
- The platform is a synthetic healthcare analytics demonstration,
  not a production clinical system.
