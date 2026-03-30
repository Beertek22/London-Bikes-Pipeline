terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project     = var.project_id
  region      = var.region
  credentials = file(var.credentials_file)
}

# ── GCS bucket (data lake) ────────────────────────────────────────
resource "google_storage_bucket" "raw_bucket" {
  name          = var.gcs_bucket_name
  location      = var.region
  force_destroy = true

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
}

# ── BigQuery dataset: raw ─────────────────────────────────────────
resource "google_bigquery_dataset" "raw" {
  dataset_id = var.bq_dataset_raw
  location   = var.region
}

# ── BigQuery dataset: mart ────────────────────────────────────────
resource "google_bigquery_dataset" "mart" {
  dataset_id = var.bq_dataset_mart
  location   = var.region
}