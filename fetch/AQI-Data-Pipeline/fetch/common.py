"""Small shared helpers for the data-acquisition scripts."""

from __future__ import annotations

import logging
import logging.handlers
import re
from datetime import UTC, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "log"

SITE_CODE_RE = re.compile(r"^[A-Za-z0-9]{1,32}$")


def setup_logging(filename: str, level: int = logging.INFO) -> None:
    """Configure console + rotating-file logging under the project log/ folder."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.handlers.RotatingFileHandler(
                LOG_DIR / filename, maxBytes=5_000_000, backupCount=3
            ),
        ],
    )


def parse_timestamp(value, context: str = "", field: str = "") -> datetime | None:
    """Parse an ISO-8601 timestamp into a naive UTC datetime.

    Returns ``None`` for empty or malformed values so one bad record cannot
    abort a whole run.
    """
    if value in (None, ""):
        return None
    try:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(UTC).replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        logging.getLogger(__name__).warning(
            "Unparseable %s for %s: %r", field or "timestamp", context or "record", value
        )
        return None


def parse_lonaqn_timestamp(value, context: str = "", field: str = "") -> datetime | None:
    """Parse LAQN timestamps: 'YYYY-MM-DD HH:MM:SS' (site list) or 'YYYY-MM-DD HH:MM' (readings)."""
    if value in (None, ""):
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    logging.getLogger(__name__).warning(
        "Unparseable %s for %s: %r", field or "timestamp", context or "record", value
    )
    return None


def normalize_keys(data):
    """Strip the ``@`` prefix that the LAQN JSON API puts on attribute keys."""
    if isinstance(data, dict):
        return {key.replace("@", ""): normalize_keys(value) for key, value in data.items()}
    if isinstance(data, list):
        return [normalize_keys(item) for item in data]
    return data


def validate_site_code(value: str, *, context: str = "site code") -> str:
    """Reject anything that is not a short alphanumeric LAQN site code."""
    if not isinstance(value, str) or not SITE_CODE_RE.fullmatch(value):
        raise ValueError(f"Invalid {context}: {value!r}")
    return value


def validate_date(value: str, *, context: str = "date") -> str:
    """Validate a DD-MM-YYYY date and return it unchanged."""
    if not isinstance(value, str):
        raise ValueError(f"Invalid {context}: {value!r}")
    try:
        datetime.strptime(value, "%d-%m-%Y")
    except ValueError as exc:
        raise ValueError(f"Invalid {context} (expected DD-MM-YYYY): {value!r}") from exc
    return value
