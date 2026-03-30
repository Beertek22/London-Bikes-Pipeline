import os
from pathlib import Path
from google.cloud import storage
from loguru import logger

BUCKET_NAME = os.environ["GCS_BUCKET_NAME"]
GCS_PREFIX = "raw/bikes"


def upload_to_gcs(local_path: Path, bucket: storage.Bucket) -> None:
    blob_name = f"{GCS_PREFIX}/{local_path.name}"
    blob = bucket.blob(blob_name)
    blob.upload_from_filename(str(local_path))
    logger.success(f"Uploaded {local_path.name} → gs://{BUCKET_NAME}/{blob_name}")


def main():
    client = storage.Client()
    bucket = client.bucket(BUCKET_NAME)

    processed_dir = Path("/tmp/processed")
    parquet_files = sorted(processed_dir.glob("*.parquet"))

    if not parquet_files:
        raise RuntimeError("No Parquet files found in /tmp/processed")

    logger.info(f"Found {len(parquet_files)} files to upload")

    for filepath in parquet_files:
        try:
            upload_to_gcs(filepath, bucket)
        except Exception as e:
            logger.error(f"Failed to upload {filepath.name}: {e}")

    logger.success("All files uploaded to GCS.")


if __name__ == "__main__":
    main()