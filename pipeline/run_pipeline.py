import ingest
import upload
import load_to_bq
from loguru import logger

if __name__ == "__main__":
    logger.info("=== Starting full pipeline ===")
    logger.info("--- Step 1: Ingest ---")
    ingest.main()
    logger.info("--- Step 2: Upload to GCS ---")
    upload.main()
    logger.info("--- Step 3: Load to BigQuery ---")
    load_to_bq.load_to_bigquery()
    logger.success("=== Pipeline complete ===")