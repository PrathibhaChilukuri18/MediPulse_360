# MediPulse 360 - System Architecture

## End-to-End Architecture

```mermaid
flowchart TD
    A[Synthetic Hospital Data] --> B[Python ETL Pipeline]
    B --> C[BigQuery Bronze]
    C --> D[BigQuery Silver]
    D --> E[BigQuery Gold]
    D --> F[dbt Transformations]
    E --> F
    F --> G[dbt Gold Models]

    H[Apache Airflow] -. Orchestrates .-> B
    H -. Orchestrates .-> F
    H -. Orchestrates .-> I[Machine Learning]
    D --> I

    J[Event Simulator] --> K[Apache Kafka]
    K --> L[Spark Structured Streaming]
    L --> M[Operational Snapshot]

    E --> N[Local FastAPI]
    I --> N
    M --> N

    I --> O[Alert Engine]
    O --> P[SQLite Alert Database]
    O --> Q[Email Notifications]
    P --> N

    N --> R[Local React Dashboard]

    E --> S[Render FastAPI]
    T[Saved ML Forecasts] --> S
    S --> U[Render React Dashboard]

    V[GitHub Repository] --> W[GitHub Actions CI]
    W --> X[Docker Deployment]
    X --> S
    X --> U
```

## Deployment Architecture

| Component | Environment |
|---|---|
| Data warehouse | Google BigQuery Sandbox |
| Data transformation | dbt and Python |
| Workflow orchestration | Local Apache Airflow |
| Event streaming | Local Apache Kafka |
| Stream processing | Local PySpark |
| Machine learning | Local Python and scikit-learn |
| Backend | FastAPI on Render and local Docker |
| Frontend | React on Render and local Docker |
| Authentication | JWT, Argon2 and RBAC |
| Alert storage | SQLite |
| Version control | GitHub |
| CI/CD | GitHub Actions and Render |
| Hosting | Render Free |

## Deployment Limitations

The project uses a zero-cost hybrid architecture.
Airflow, Kafka, Spark and automated notifications run locally.
The cloud application uses BigQuery data and saved ML forecasts
in snapshot mode. Cloud SQLite storage is not persistent across
instance restarts.

The system uses synthetic healthcare data for demonstration
and is not intended for clinical decision-making.
