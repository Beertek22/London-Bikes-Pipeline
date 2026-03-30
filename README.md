# London Bikes Pipeline

End-to-end batch data pipeline for TfL Santander Cycle hire data.

## Problem description

This project builds a data pipeline that ingests London bike rental data
from Transport for London (TfL), processes it, and visualises rental
patterns across stations and time. The dashboard answers two questions:
- Which stations are the busiest departure points?
- How do daily rentals vary across the year?

## Architecture
```
TfL S3 (CSV) -> GCS (Parquet) -> BigQuery raw -> dbt -> BigQuery mart -> Looker Studio
```

Orchestrated by Kestra running on a daily schedule.

## Technologies

| Layer | Tool |
|---|---|
| Cloud | GCP (GCS + BigQuery) |
| IaC | Terraform |
| Orchestration | Kestra |
| Ingestion | Python (pandas, pyarrow) |
| Data lake | Google Cloud Storage |
| Data warehouse | BigQuery (partitioned + clustered) |
| Transformations | dbt |
| Dashboard | Looker Studio |
| Containerisation | Docker + Docker Compose |

## Dataset

TfL Santander Cycles journey data - publicly available at
https://cycling.data.tfl.gov.uk/#!usage-stats/
Weekly CSV files covering bike rental journeys across London.
The pipeline downloads the 12 most recent files (~4.6M rows).

## Dashboard

[View the Looker Studio dashboard](https://lookerstudio.google.com/reporting/4256e740-2a98-433a-8cc7-7741f223c371)

Tile 1: Daily bike rentals over time (temporal)
Tile 2: Top 20 busiest departure stations (categorical)

## How to reproduce

### Prerequisites
- Docker Desktop
- GCP account with a project created
- GCP service account key with Storage Admin + BigQuery Admin roles

### Setup

### Setup

1. Clone the repo:
```bash
git clone https://github.com/Beertek22/london-bikes-pipeline
cd london-bikes-pipeline
```

2. Enable required GCP APIs in your project:
```bash
gcloud services enable storage.googleapis.com bigquery.googleapis.com iam.googleapis.com
```
Or enable them manually in the GCP Console under APIs & Services.

3. Add your GCP service account key:
```bash
mkdir secrets
cp /path/to/your-key.json secrets/gcp-key.json
```

4. Create `.env` from the template:
```bash
cp .env.example .env
# Edit .env with your GCP project details
```

5. Set up Terraform variables:
```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Edit terraform/terraform.tfvars with your GCP project details
```

6. Provision GCP infrastructure (GCS bucket + BigQuery datasets):

**PowerShell (Windows):**
```powershell
docker run --rm -it `
  -v "${PWD}/terraform:/workspace" `
  -v "${PWD}/secrets:/secrets" `
  -w /workspace `
  hashicorp/terraform:1.7 init

docker run --rm -it `
  -v "${PWD}/terraform:/workspace" `
  -v "${PWD}/secrets:/secrets" `
  -w /workspace `
  hashicorp/terraform:1.7 apply
```

**bash (Linux/macOS):**
```bash
docker run --rm -it \
  -v "${PWD}/terraform:/workspace" \
  -v "${PWD}/secrets:/secrets" \
  -w /workspace \
  hashicorp/terraform:1.7 init

docker run --rm -it \
  -v "${PWD}/terraform:/workspace" \
  -v "${PWD}/secrets:/secrets" \
  -w /workspace \
  hashicorp/terraform:1.7 apply
```

7. Build all Docker images and start Kestra:
```bash
docker compose build
docker compose up kestra -d
# Wait ~30 seconds for Kestra to fully start
```

8. Import the pipeline flow into Kestra:
- Open http://localhost:8080
- Go to Flows → Create
- Switch to the Source tab
- Paste the contents of `kestra/flows/bike_pipeline.yml`
- Click Save

9. Run the pipeline manually:

**PowerShell (Windows):**
```powershell
docker compose run --rm pipeline sh -c `
  "python ingest.py && python upload.py && python load_to_bq.py"
docker compose run --rm dbt run
docker compose run --rm dbt test
```

**bash (Linux/macOS):**
```bash
docker compose run --rm pipeline sh -c \
  "python ingest.py && python upload.py && python load_to_bq.py"
docker compose run --rm dbt run
docker compose run --rm dbt test
```

Or trigger it from the Kestra UI at http://localhost:8080 by opening
the `bike_pipeline` flow and clicking Execute.

The pipeline also runs automatically every day at 06:00 UTC via the
built-in Kestra schedule.

## BigQuery table design

**`bikes_raw.bike_rentals`**
- Partitioned by `start_date` (MONTH)
- Clustered by `startstation_name`, `endstation_name`
- Reduces query cost for station-based and time-based dashboard queries

**`bikes_mart.mart_daily_trips`**
- 184 rows — one per day
- Pre-aggregated trip counts and averages

**`bikes_mart.mart_station_trips`**
- 811 rows — one per station
- Pre-aggregated departure counts per station