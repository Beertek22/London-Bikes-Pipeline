variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "europe-west2"
}

variable "credentials_file" {
  description = "Path to GCP service account key JSON"
  type        = string
}

variable "gcs_bucket_name" {
  description = "Name of the GCS bucket for raw data"
  type        = string
}

variable "bq_dataset_raw" {
  description = "BigQuery dataset for raw data"
  type        = string
  default     = "bikes_raw"
}

variable "bq_dataset_mart" {
  description = "BigQuery dataset for mart/dashboard data"
  type        = string
  default     = "bikes_mart"
}