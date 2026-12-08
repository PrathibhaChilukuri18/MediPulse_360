import logging

from functools import lru_cache
from google.cloud import bigquery

PROJECT_ID = "medipulse-360"
LOCATION = "US"

logger = logging.getLogger("medipulse")


@lru_cache(maxsize=1)
def get_bigquery_client():

    return bigquery.Client(
        project=PROJECT_ID,
        location=LOCATION
    )


def execute_query(query, parameters=None):

    client = get_bigquery_client()

    job_config = bigquery.QueryJobConfig(
        query_parameters=parameters or [],
        use_query_cache=True,
        maximum_bytes_billed=1000000000
    )

    try:

        job = client.query(
            query,
            job_config=job_config
        )

        results = job.result(timeout=60)

        return [
            dict(row.items())
            for row in results
        ]

    except Exception:

        logger.exception("BigQuery query failed")
        raise


def test_connection():

    query = """
        SELECT COUNT(*) AS total_patients
        FROM `medipulse-360.gold.dim_patient`
    """

    result = execute_query(query)

    print("=" * 60)
    print("MEDIPULSE 360 - BIGQUERY CONNECTION")
    print("=" * 60)

    print("Project:", PROJECT_ID)
    print("Location:", LOCATION)
    print("Total patients:", result[0]["total_patients"])
    print("BigQuery connection successful")

    print("=" * 60)


if __name__ == "__main__":
    test_connection()