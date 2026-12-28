#!/usr/bin/python3
"""Fetch LAQN readings for one site and upsert them into MySQL."""

from __future__ import annotations

import os
import argparse
import logging
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import requests
import sqlalchemy as db
import xmltodict
from requests.adapters import HTTPAdapter

if (sys.maxsize > 2**32):
# 64bit
    from saxonche import PySaxonProcessor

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
        validate_date,
        validate_site_code,
    )
except ImportError:  # running as a module
    from catch.common import (
        normalize_keys,
        parse_lonaqn_timestamp,
        setup_logging,
        validate_date,
        validate_site_code,
    )

from config import get_config

logger = logging.getLogger(__name__)

XSLT_PATH = Path(__file__).with_name("lonaqn-transform.xslt")

COLUMNS = [
    ("Species", db.String(255)),
    ("Unit", db.String(255)),
    ("SiteCode", db.String(255)),
    ("MeasurementDateGMT", db.DateTime),
    ("Data", db.Float),
]

PRIMARY_KEY = ("SiteCode", "Species", "MeasurementDateGMT")


def fetch_xml(cfg, site_code: str, start_date: str, end_date: str) -> str:
    """Fetch the LAQN wide XML for one site and date range."""
    retries = Retry(
        total=5,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    url = (
        f"{cfg.lonaqn_url_root}Data/Wide/Site/SiteCode={quote(site_code)}/"
        f"StartDate={quote(start_date)}/EndDate={quote(end_date)}"
    )
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retries))
        response = session.get(url, timeout=(60, 180))
        response.raise_for_status()
        text = response.text

    if not text.strip():
        raise ValueError(f"Empty response from LAQN for site {site_code}")
    return text


def transform(xml_text: str, site_code: str) -> list:
    """Flatten the LAQN XML with the XSLT and build staging rows."""

    if (sys.maxsize > 2**32):
# 64bit
        proc = PySaxonProcessor(license=False)
        xsltproc = proc.new_xslt30_processor()
        srcxmldoc = proc.parse_xml(xml_text=xml_text)
        executable = xsltproc.compile_stylesheet(stylesheet_file=str(XSLT_PATH))
        outxmldoc = executable.transform_to_string(xdm_node=srcxmldoc)
    else:
# 32bit
        INPUT_XML_FILE = os.getenv('INPUT_XML_FILE', "/tmp/input.xml")
        OUTPUT_XML_FILE = os.getenv('OUTPUT_XML_FILE', "/tmp/output.xml")
        INPUT_FIFO = os.getenv('INPUT_FIFO', "/tmp/cmdin")
        OUTPUT_FIFO = os.getenv('OUTPUT_FIFO', "/tmp/cmdout")
        CMD_PROCESS = "PROC"

        xml_input_file = open( INPUT_XML_FILE , "w" ) 
        xml_input_file.write(xml_text)
        xml_input_file.close()

        with open ( INPUT_FIFO , "w" ) as fp:
            fp.write("PROC") 

        with open ( OUTPUT_FIFO, "r" ) as fp:
            rval = fp.readline()

        xml_output_file = open ( OUTPUT_XML_FILE , "r" )
        outxmldoc = xml_output_file.read()
        xml_output_file.close()

    parsed = normalize_keys(xmltodict.parse(outxmldoc))
    try:
        measurements = parsed["AirQualityData"]["RawAQData"]["Data"]
    except (KeyError, TypeError) as exc:
        raise ValueError(
            f"Unexpected XML shape from LAQN for site {site_code}"
        ) from exc
    if isinstance(measurements, dict):
        measurements = [measurements]
    if not isinstance(measurements, list):
        raise ValueError(f"Expected a list of readings for site {site_code}")

    rows = []
    for measurement in measurements:
        measured_at = parse_lonaqn_timestamp(
            measurement.get("MeasurementDateGMT"), site_code, "MeasurementDateGMT"
        )
        if measured_at is None:
            continue

        index = 1
        while True:
            species = measurement.get(f"Data{index}Species")
            if species is None:
                break
            raw_value = measurement.get(f"Data{index}")
            try:
                data_value = (
                    None
                    if raw_value in (None, "")
                    else float(raw_value)
                )
            except (TypeError, ValueError):
                data_value = None
            rows.append(
                {
                    "Species": species,
                    "Unit": measurement.get(f"Data{index}Unit"),
                    "SiteCode": site_code,
                    "MeasurementDateGMT": measured_at,
                    "Data": data_value,
                }
            )
            index += 1
    return rows


def _table(metadata: db.MetaData) -> db.Table:
    return db.Table(
        "lonaqn_sensordata_staging",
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
        if "Data" in update_columns:
            update_columns["Data"] = db.func.coalesce(stmt.inserted["Data"], table.c.Data)
        if update_columns:
            stmt = stmt.on_duplicate_key_update(update_columns)
        conn.execute(stmt)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sitecode", help="LAQN site code, e.g. MY1")
    parser.add_argument(
        "startdate",
        nargs="?",
        help="start date DD-MM-YYYY (default: yesterday)",
    )
    parser.add_argument(
        "enddate",
        nargs="?",
        help="end date DD-MM-YYYY (default: today)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="fetch and validate data without writing to the database",
    )
    args = parser.parse_args(argv)

    setup_logging("lonaqn.log")
    try:
        site_code = validate_site_code(args.sitecode)
        start_date = args.startdate or (
            date.today() - timedelta(days=1)
        ).strftime("%d-%m-%Y")
        end_date = args.enddate or date.today().strftime("%d-%m-%Y")
        validate_date(start_date, context="start date")
        validate_date(end_date, context="end date")
        if datetime.strptime(start_date, "%d-%m-%Y") > datetime.strptime(
            end_date, "%d-%m-%Y"
        ):
            raise ValueError("Start date must not be after end date")

        cfg = get_config()
        logger.info("DB target: %s", cfg.safe_summary())
        logger.info("Fetching LAQN site %s from %s to %s", site_code, start_date, end_date)

        xml_text = fetch_xml(cfg, site_code, start_date, end_date)
        rows = transform(xml_text, site_code)
        logger.info("Parsed %d readings for site %s", len(rows), site_code)

        if args.dry_run:
            logger.info("Dry run complete; no database changes made")
            return 0

        engine = cfg.create_engine()
        load(engine, rows)
        logger.info("Upserted %d readings for site %s", len(rows), site_code)
        return 0
    except Exception:
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
