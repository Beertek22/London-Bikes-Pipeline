import requests
import pandas as pd
from pathlib import Path
from loguru import logger
from xml.etree import ElementTree as ET
import re
import pyarrow as pa
import pyarrow.parquet as pq

# S3 XML listing endpoint (bucket API)
S3_API_URL = "https://s3-eu-west-1.amazonaws.com/cycling.data.tfl.gov.uk"
# Direct file download base (the TfL browser hostname)
DOWNLOAD_BASE = "https://cycling.data.tfl.gov.uk"

RAW_DIR = Path("/tmp/raw")
PROCESSED_DIR = Path("/tmp/processed")
N_FILES = 12


def discover_file_list() -> list[str]:
    """Page through the real S3 API to get all journey CSV keys."""
    logger.info("Fetching file listing from S3 API...")
    ns = "http://s3.amazonaws.com/doc/2006-03-01/"
    all_keys = []
    marker = ""

    while True:
        params = {"prefix": "usage-stats/"}
        if marker:
            params["marker"] = marker

        response = requests.get(S3_API_URL, params=params, timeout=30)
        response.raise_for_status()

        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as e:
            logger.error(f"Could not parse S3 XML: {e}")
            logger.debug(f"Response preview: {response.text[:300]}")
            break

        keys = [el.text for el in root.findall(f".//{{{ns}}}Key") if el.text]
        journey_keys = [
            k for k in keys
            if "JourneyDataExtract" in k and k.endswith(".csv")
        ]
        all_keys.extend(journey_keys)

        truncated = root.find(f"{{{ns}}}IsTruncated")
        if truncated is None or truncated.text.lower() != "true":
            break
        if keys:
            marker = keys[-1]
        else:
            break

    def extract_number(key: str) -> int:
        match = re.search(r'(\d+)JourneyDataExtract', Path(key).name)
        return int(match.group(1)) if match else 0

    all_keys = sorted(set(all_keys), key=extract_number)
    logger.info(f"Found {len(all_keys)} journey data files total")
    return all_keys


def download_file(s3_key: str) -> Path:
    """Download using the direct TfL hostname URL."""
    filename = Path(s3_key).name
    dest = RAW_DIR / filename
    if dest.exists():
        logger.info(f"Already cached: {filename}")
        return dest
    url = f"{DOWNLOAD_BASE}/{s3_key}"
    logger.info(f"Downloading {filename}...")
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    dest.write_bytes(response.content)
    logger.success(f"Saved: {filename}")
    return dest


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )
    rename_map = {
        "number":               "rental_id",
        "total_duration_(ms)":  "duration_ms",
        "total_duration":       "duration_str",   # different target to avoid clash
        "bike_number":          "bike_id",
        "start_station_number": "startstation_id",
        "start_station":        "startstation_name",
        "end_station_number":   "endstation_id",
        "end_station":          "endstation_name",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    # Drop duplicate columns if any slipped through
    df = df.loc[:, ~df.columns.duplicated()]
    return df


def load_and_clean(filepath: Path) -> pd.DataFrame | None:
    try:
        df = pd.read_csv(filepath)
    except Exception as e:
        logger.error(f"Could not read {filepath.name}: {e}")
        return None

    df = normalise_columns(df)

    if "rental_id" not in df.columns or "start_date" not in df.columns:
        logger.warning(
            f"Skipping {filepath.name} — missing required columns. "
            f"Got: {list(df.columns)}"
        )
        return None

    # Detect date format from the first non-null value
    for col in ["start_date", "end_date"]:
        if col not in df.columns:
            continue
        sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else ""
        if isinstance(sample, str) and len(sample) > 4 and sample[4] == "-":
            df[col] = pd.to_datetime(df[col], format="%Y-%m-%d %H:%M", errors="coerce")
        else:
            df[col] = pd.to_datetime(df[col], dayfirst=True, errors="coerce")
        # Strip timezone to ensure clean DATETIME type in Parquet
        if hasattr(df[col].dt, "tz") and df[col].dt.tz is not None:
            df[col] = df[col].dt.tz_localize(None)

    df = df.dropna(subset=["rental_id", "start_date"])
    if df.empty:
        logger.warning(f"No valid rows in {filepath.name}")
        return None

    desired = [
        "rental_id", "bike_id", "bike_model",
        "start_date", "startstation_id", "startstation_name",
        "end_date", "endstation_id", "endstation_name",
        "duration_ms",
    ]
    df = df[[c for c in desired if c in df.columns]]
    # Force consistent nullable types so all Parquet files have identical schemas
    int_cols = ["rental_id", "bike_id", "startstation_id", "endstation_id"]
    float_cols = ["duration_ms"]
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    df["year_month"] = df["start_date"].dt.to_period("M").astype(str)
    logger.info(f"  {len(df):,} rows from {filepath.name}")
    return df


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    all_keys = discover_file_list()
    if not all_keys:
        raise RuntimeError("No files discovered. Check network access.")

    recent_keys = all_keys[-N_FILES:]
    logger.info(f"Will download {len(recent_keys)} most recent files:")
    for k in recent_keys:
        logger.info(f"  {k}")

    all_frames = []
    for key in recent_keys:
        try:
            filepath = download_file(key)
            df = load_and_clean(filepath)
            if df is not None:
                all_frames.append(df)
        except Exception as e:
            logger.error(f"Failed on {key}: {e}")

    if not all_frames:
        raise RuntimeError("No data was successfully processed.")

    combined = pd.concat(all_frames, ignore_index=True)
    logger.info(f"Total rows combined: {len(combined):,}")

    for period, group in combined.groupby("year_month"):
        out_path = PROCESSED_DIR / f"bikes_{period}.parquet"
        df_out = group.drop(columns=["year_month"])

        schema = pa.schema([
            pa.field("rental_id", pa.int64(), nullable=True),
            pa.field("bike_id", pa.int64(), nullable=True),
            pa.field("bike_model", pa.string(), nullable=True),
            pa.field("start_date", pa.timestamp("us"), nullable=True),
            pa.field("startstation_id", pa.int64(), nullable=True),
            pa.field("startstation_name", pa.string(), nullable=True),
            pa.field("end_date", pa.timestamp("us"), nullable=True),
            pa.field("endstation_id", pa.int64(), nullable=True),
            pa.field("endstation_name", pa.string(), nullable=True),
            pa.field("duration_ms", pa.float64(), nullable=True),
        ])

        existing_fields = [f for f in schema if f.name in df_out.columns]
        schema = pa.schema(existing_fields)

        table = pa.Table.from_pandas(df_out, schema=schema, safe=False)
        pq.write_table(table, out_path)
        logger.success(f"Saved {len(df_out):,} rows → {out_path.name}")

    logger.success("Ingestion complete.")


if __name__ == "__main__":
    main()