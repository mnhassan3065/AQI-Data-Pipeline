#!/usr/bin/python3
"""Fetch the latest Breathe London readings and upsert them into MySQL."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from urllib.parse import urlencode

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

BATCH_SIZE = 1000

def make_session(cfg) -> requests.Session:
    """ HTTP session with the API key, retries and backoff configured """
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    session = requests.Session()
    session.headers.update(
            {
                "X-API-Key": cfg.breathe_api_key,
                "Content-Type": "application/json",
            }
    )
    session.mount("https://", HTTPAdapter(max_retries=retry_strategy))
    return session

def fetch_sensordata(cfg, params: dict | None = None, session=None) -> list:
    """Fetch SensorData with retiries and a bounded timeout.
    no params: the latest hour for all sensors.
    params with SiteCode, startTiime, endTIme,: that site's reading in the window."""

    own_session = session is None
    if own_session:
          session = make_session(cfg)
    try:
        response = session.get(
            cfg.breathe_url_root + "SensorData",
            params=urlencode(params,safe=":") if params else None,
            timeout=(5, 30),
        )
        response.raise_for_status()
        data = response.json()

    finally:
            if own_session:
                    session.close()
    if not isinstance(data, list):
          raise ValueError("Expected a JSON list from SensorData")
    return data

def api_time(value) -> str:
    """ format a naive UTC datetime the way the Breathe API Expects."""
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")

def site_codes(engine) -> list:
    """All Breathe site codes known in breathe_staging."""
    with engine.connect() as conn:
          result = conn.execute(
                db.text("SELECT DISTINCT SiteCode FROM breathe_staging "
                "where SiteCode IS NOT NULL ORDER BY SiteCode"
                )
          )
          return [row[0] for row in result]

def fetch_range(cfg, codes: list, start, end, session=None) -> list:
    """Fetch a time window one site at a time; one failing site does not stop the others."""
    records = []
    failed_sites = []
    with make_session(cfg) as session:
          for number, code in enumerate(codes, start=1):
                params = {
                      "SiteCode": code,
                      "startTime": api_time(start),
                      "endTime": api_time(end),
                }
                try:
                    data = fetch_sensordata(cfg, params=params, session=session)
                    records.extend(data)
                    logger.info("[%d/%d] %s: %d records", number, len(codes), code, len(data))
                except Exception as exc:
                    failed_sites.append(code)
                    logger.warning("[%d/%d] %s failed: %s", number, len(codes), code, exc)
    if failed_sites:
        logger.warning("%d site(s) failed: %s", len(failed_sites), ", ".join(failed_sites))
    return records

def transform(records: list) -> list:
                """Map API records onto staging rows, skipping any records that are missing required fields."""
                rows = []
                for record in records:
                        if not isinstance(record, dict):
                            logger.warning("Skipping non-dict record: %r", record)
                            continue
                       
                        site_code = record.get("SiteCode")
                        species = record.get("Species")
                        measured_at = parse_timestamp(record.get("DateTime"), site_code, "DateTime")
                        if not site_code or not species or measured_at is None:
                            logger.warning("Skipping record with missing required fields: %r", record)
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
    """Upsert readings in a single transaction, in batches."""
    if not rows:
        return
    metadata = db.MetaData()
    table = _table(metadata)
    metadata.create_all(engine)

    with engine.begin() as conn:
        for first in range(0, len(rows), BATCH_SIZE):
            stmt = mysql_insert(table).values(rows[first:first + BATCH_SIZE])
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

    parser.add_argument(
            "--start",
            help="backfill window start,UTC, e.g. 2026-12-09T20:00:00Z (needs --end)",
    )

    parser.add_argument(
            "--end",
            help="backfill window end, UTC, e.g. 2026-12-16T18:00:00Z (needs --start)",
    )
    args = parser.parse_args(argv)

    if bool(args.start) != bool(args.end):
        parser.error("--start and --end must be given together")
    start = end = None
    if args.start:
        start = parse_timestamp(args.start, "command line", "--start")
        end = parse_timestamp(args.end, "command line", "--end")

    setup_logging("breathe.log")
    try:
        cfg = get_config()
        logger.info("DB target: %s", cfg.safe_summary())
        engine = None

        if start is None:
            records = fetch_sensordata(cfg)
        else:
            engine = cfg.create_engine()
            codes = site_codes(engine)
            logger.info(
                    "Backfill %s to %s for %d sites", api_time(start), api_time(end), len(codes)
            )
            records = fetch_range(cfg, codes, start, end)

        rows = transform(records)
        logger.info("Fetched %d valid readings", len(rows))

        if args.dry_run:
            logger.info("Dry run complete; no database changes made")
            return 0

        engine = engine or cfg.create_engine()
        load(engine, rows)
        logger.info("Upserted %d readings into breathe_sensordata_staging", len(rows))
        return 0
    except Exception:
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
