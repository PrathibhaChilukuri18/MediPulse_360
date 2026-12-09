FROM python:3.11-slim

RUN pip install --no-cache-dir dbt-core==1.10.2 dbt-bigquery==1.10.2

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

WORKDIR /project

ENTRYPOINT ["dbt"]
