output "bucket_name" {
  value = google_storage_bucket.raw_bucket.name
}

output "bq_raw_dataset" {
  value = google_bigquery_dataset.raw.dataset_id
}

output "bq_mart_dataset" {
  value = google_bigquery_dataset.mart.dataset_id
}