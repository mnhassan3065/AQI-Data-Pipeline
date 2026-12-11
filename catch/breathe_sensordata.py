#!/usr/bin/python3
"""Fetch the latest Breathe London readings and upsert them into MySQL."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import requests
import sqlalchemy as db
from requests.adapters import HTTPAdapter
from sqlalchemy.dialects.mysql import insert as mysql_insert
from urllib3.util.retry import Retry

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:  # running as a script (catch/ is on sys.path)
    from common import parse_timestamp, setup_logging
except ImportError:  # running as a module
    from catch.common import parse_timestamp, setup_logging

from config import get_config

logger = logging.getLogger(__name__)

COLUMNS = [
    ("Species", db.String(255)),
    ("Source", db.String(255)),
    ("Units", db.String(255)),
    ("SiteCode", db.String(255)),
    ("DateTime", db.DateTime),
    ("Duration", db.String(255)),
    ("ScaledValue", db.Float),
    ("RatificationStatus", db.String(255)),
    ("SensorContract", db.String(255)),
]

PRIMARY_KEY = ("SiteCode", "Species", "DateTime")


def fetch_sensordata(cfg) -> list:
    """Fetch SensorData with retries and a bounded timeout."""
    retries = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    with requests.Session() as session:
        session.headers.update(
            {
                "X-API-KEY": cfg.breathe_api_key,
                "Content-Type": "application/json",
            }
        )
        session.mount("https://", HTTPAdapter(max_retries=retries))
        response = session.get(cfg.breathe_url_root + "SensorData", timeout=(5, 30))
        response.raise_for_status()
        data = response.json()

    if not isinstance(data, list):
        raise ValueError("Expected a JSON list from SensorData")
    return data


def transform(records: list) -> list:
    """Map API records onto staging rows, skipping records missing key fields."""
    rows = []
    for record in records:
        if not isinstance(record, dict):
            logger.warning("Skipping non-object record: %r", record)
            continue

        site_code = record.get("SiteCode")
        species = record.get("Species")
        measured_at = parse_timestamp(record.get("DateTime"), site_code, "DateTime")
        if not site_code or not species or measured_at is None:
            logger.warning("Skipping incomplete reading: %r", record)
            continue

        rows.append(
            {
                "Species": species,
                "Source": record.get("Source"),
                "Units": record.get("Units"),
                "SiteCode": site_code,
                "DateTime": measured_at,
                "Duration": record.get("Duration"),
                "ScaledValue": record.get("ScaledValue"),
                "RatificationStatus": record.get("RatificationStatus"),
                "SensorContract": record.get("SensorContract"),
            }
        )
    return rows


def _table(metadata: db.MetaData) -> db.Table:
    return db.Table(
        "breathe_sensordata_staging",
        metadata,
        *(
            db.Column(name, col_type, primary_key=(name in PRIMARY_KEY))
            for name, col_type in COLUMNS
        ),
    )


def load(engine, rows: list) -> None:
    """Upsert readings in a single transaction."""
    if not rows:
        return
    metadata = db.MetaData()
    table = _table(metadata)
    metadata.create_all(engine)

    with engine.begin() as conn:
        stmt = mysql_insert(table).values(rows)
        update_columns = {
            column.name: stmt.inserted[column.name]
            for column in table.columns
            if column.name not in PRIMARY_KEY
        }
        if update_columns:
            stmt = stmt.on_duplicate_key_update(update_columns)
        conn.execute(stmt)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="fetch and validate data without writing to the database",
    )
    args = parser.parse_args(argv)

    setup_logging("breathe.log")
    try:
        cfg = get_config()
        logger.info("DB target: %s", cfg.safe_summary())

        records = fetch_sensordata(cfg)
        rows = transform(records)
        logger.info("Fetched %d valid readings", len(rows))

        if args.dry_run:
            logger.info("Dry run complete; no database changes made")
            return 0

        engine = cfg.create_engine()
        load(engine, rows)
        logger.info("Upserted %d readings into breathe_sensordata_staging", len(rows))
        return 0
    except Exception:
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
