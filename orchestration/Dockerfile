FROM apache/airflow:2.10.5-python3.11

USER root

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

USER airflow

RUN python -m venv /opt/airflow/medipulse-venv && \
    /opt/airflow/medipulse-venv/bin/pip install --no-cache-dir \
    pandas==2.2.3 \
    numpy==2.2.6 \
    scipy==1.15.3 \
    scikit-learn==1.6.1 \
    faker \
    joblib \
    pyarrow \
    requests \
    google-cloud-bigquery \
    dbt-core==1.10.2 \
    dbt-bigquery==1.10.2
