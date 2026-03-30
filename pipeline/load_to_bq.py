import os
from google.cloud import bigquery
from loguru import logger

PROJECT_ID = os.environ["GCP_PROJECT_ID"]
DATASET_RAW = os.environ["BQ_DATASET_RAW"]
BUCKET_NAME = os.environ["GCS_BUCKET_NAME"]
TABLE_ID = f"{PROJECT_ID}.{DATASET_RAW}.bike_rentals"
GCS_URI = f"gs://{BUCKET_NAME}/raw/bikes/*.parquet"

def load_to_bigquery() -> None:
    client = bigquery.Client(project=PROJECT_ID)

    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        autodetect=True,
        time_partitioning=bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.MONTH,
            field="start_date",
        ),
        clustering_fields=["startstation_name", "endstation_name"],
    )

    logger.info(f"Loading {GCS_URI} → {TABLE_ID}")
    load_job = client.load_table_from_uri(GCS_URI, TABLE_ID, job_config=job_config)
    load_job.result()

    table = client.get_table(TABLE_ID)
    logger.success(
        f"Loaded {table.num_rows:,} rows into {TABLE_ID} "
        f"({table.num_bytes / 1024 / 1024:.1f} MB)"
    )
    logger.info("Partitioned by: start_date (MONTH)")
    logger.info("Clustered by: startstation_name, endstation_name")


if __name__ == "__main__":
    load_to_bigquery()