#!/usr/bin/python3
"""Fetch the LAQN monitoring-site list and upsert it into MySQL."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from urllib.parse import quote

import requests
import sqlalchemy as db
from requests.adapters import HTTPAdapter
from sqlalchemy.dialects.mysql import insert as mysql_insert
from urllib3.util.retry import Retry

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:  # running as a script (catch/ is on sys.path)
    from common import (
        normalize_keys,
        parse_lonaqn_timestamp,
        setup_logging,
    )
except ImportError:  # running as a module
    from catch.common import (
        normalize_keys,
        parse_lonaqn_timestamp,
        setup_logging,
    )

from config import get_config

logger = logging.getLogger(__name__)

COLUMNS = [
    ("LocalAuthorityCode", db.Integer),
    ("LocalAuthorityName", db.String(255)),
    ("SiteCode", db.String(255)),
    ("SiteName", db.String(255)),
    ("SiteType", db.String(255)),
    ("DateClosed", db.DateTime),
    ("DateOpened", db.DateTime),
    ("Latitude", db.Float),
    ("Longitude", db.Float),
    ("LatitudeWGS84", db.Float),
    ("LongitudeWGS84", db.Float),
    ("DisplayOffsetX", db.Float),
    ("DisplayOffsetY", db.Float),
    ("DataOwner", db.String(255)),
    ("DataManager", db.String(255)),
    ("SiteLink", db.String(255)),
]

PRIMARY_KEY = ("SiteCode",)


def fetch_sites(cfg) -> list:
    """Fetch the LAQN site list with retries and a bounded timeout."""
    retries = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    url = (
        f"{cfg.lonaqn_url_root}Information/MonitoringSites/"
        f"GroupName={quote(cfg.lonaqn_group_name)}/{quote(cfg.lonaqn_format)}"
    )
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retries))
        response = session.get(url, timeout=(30, 60))
        response.raise_for_status()
        data = response.json()

    data = normalize_keys(data)
    try:
        sites = data["Sites"]["Site"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Unexpected JSON shape from LAQN MonitoringSites") from exc
    if not isinstance(sites, list):
        raise ValueError("Expected a list of LAQN sites")
    return sites


def transform(sites: list) -> list:
    """Map LAQN site records onto staging rows."""
    rows = []
    for site in sites:
        if not isinstance(site, dict):
            logger.warning("Skipping non-object record: %r", site)
            continue
        site_code = site.get("SiteCode")
        if not site_code:
            logger.warning("Skipping record with no SiteCode")
            continue

        rows.append(
            {
                "LocalAuthorityCode": site.get("LocalAuthorityCode"),
                "LocalAuthorityName": site.get("LocalAuthorityName"),
                "SiteCode": site_code,
                "SiteName": site.get("SiteName"),
                "SiteType": site.get("SiteType"),
                "DateClosed": parse_lonaqn_timestamp(
                    site.get("DateClosed"), site_code, "DateClosed"
                ),
                "DateOpened": parse_lonaqn_timestamp(
                    site.get("DateOpened"), site_code, "DateOpened"
                ),
                "Latitude": site.get("Latitude") or None,
                "Longitude": site.get("Longitude") or None,
                "LatitudeWGS84": site.get("LatitudeWGS84") or None,
                "LongitudeWGS84": site.get("LongitudeWGS84") or None,
                "DisplayOffsetX": site.get("DisplayOffsetX") or None,
                "DisplayOffsetY": site.get("DisplayOffsetY") or None,
                "DataOwner": site.get("DataOwner"),
                "DataManager": site.get("DataManager"),
                "SiteLink": site.get("SiteLink"),
            }
        )
    return rows


def _table(metadata: db.MetaData) -> db.Table:
    return db.Table(
        "lonaqn_staging",
        metadata,
        *(
            db.Column(name, col_type, primary_key=(name in PRIMARY_KEY))
            for name, col_type in COLUMNS
        ),
    )


def load(engine, rows: list) -> None:
    """Upsert sites in a single transaction."""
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

    setup_logging("lonaqn.log")
    try:
        cfg = get_config()
        logger.info("DB target: %s", cfg.safe_summary())

        sites = fetch_sites(cfg)
        rows = transform(sites)
        logger.info("Fetched %d LAQN sites", len(rows))

        if args.dry_run:
            logger.info("Dry run complete; no database changes made")
            return 0

        engine = cfg.create_engine()
        load(engine, rows)
        logger.info("Upserted %d sites into lonaqn_staging", len(rows))
        return 0
    except Exception:
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
