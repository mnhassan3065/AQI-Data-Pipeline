#!/usr/bin/python3
"""Fetch Breathe sensor metadata and load it into the local MySQL staging table."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import requests
import sqlalchemy as db
from requests.adapters import HTTPAdapter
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

# Column definitions mirror database/tables.sql.
COLUMNS = [
    ("SiteCode", db.String(255)),
    ("SiteName", db.String(255)),
    ("DeviceCode", db.String(255)),
    ("InstallationCode", db.String(255)),
    ("Facility", db.String(255)),
    ("Latitude", db.Float),
    ("Longitude", db.Float),
    ("Borough", db.String(255)),
    ("SiteClassification", db.String(255)),
    ("SensorHeightAboveGround", db.Float),
    ("DistanceToKerb", db.Float),
    ("SponsorName", db.String(255)),
    ("SiteLocationType", db.String(255)),
    ("StartDate", db.DateTime),
    ("EndDate", db.DateTime),
    ("PowerTag", db.String(255)),
    ("SiteDescription", db.Text),
    ("SitePhotoURL", db.String(255)),
    ("SensorContract", db.String(255)),
]

PRIMARY_KEY = "InstallationCode"


def fetch_sensors(cfg) -> list:
    """Fetch ListSensors with retries and a bounded timeout."""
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
        response = session.get(cfg.breathe_url_root + "ListSensors", timeout=(5, 30))
        response.raise_for_status()
        data = response.json()

    if not isinstance(data, list):
        raise ValueError("Expected a JSON list from ListSensors")
    return data


def transform(sensors: list) -> list:
    """Map API records onto staging-table rows, skipping invalid records."""
    rows = []
    for sensor in sensors:
        if not isinstance(sensor, dict):
            logger.warning("Skipping non-object record: %r", sensor)
            continue
        site_code = sensor.get("SiteCode")
        if not site_code:
            logger.warning("Skipping record with no SiteCode")
            continue

        row = {}
        for name in dict(COLUMNS):
            if name in ("StartDate", "EndDate"):
                row[name] = parse_timestamp(sensor.get(name), site_code, name)
            else:
                row[name] = sensor.get(name)
        if not row.get(PRIMARY_KEY):
            logger.warning("Skipping record with no %s: %r", PRIMARY_KEY, site_code)
            continue
        rows.append(row)
    return rows


def _table(metadata: db.MetaData) -> db.Table:
    return db.Table(
        "breathe_staging",
        metadata,
        *(
            db.Column(name, col_type, primary_key=(name == PRIMARY_KEY))
            for name, col_type in COLUMNS
        ),
    )


def load(engine, rows: list) -> None:
    """Replace the staging snapshot atomically, so reruns never duplicate rows."""
    metadata = db.MetaData()
    table = _table(metadata)
    metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(db.delete(table))
        if rows:
            conn.execute(db.insert(table), rows)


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

        sensors = fetch_sensors(cfg)
        rows = transform(sensors)
        if not rows:
            raise RuntimeError(
                "No valid sensor records returned; refusing to replace staging data"
            )
        logger.info("Fetched %d valid sensor records", len(rows))

        if args.dry_run:
            for row in rows[:5]:
                logger.info(
                    "Dry run - would load %s / %s",
                    row["SiteCode"],
                    row["DeviceCode"],
                )
            logger.info("Dry run complete; no database changes made")
            return 0

        engine = cfg.create_engine()
        load(engine, rows)
        logger.info("Loaded %d records into breathe_staging", len(rows))
        return 0
    except Exception:
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
