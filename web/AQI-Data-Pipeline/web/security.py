"""Small, dependency-free security helpers used by the Flask app.

Keeping these functions pure makes them easy to unit-test without a database
or a running web server.
"""

from __future__ import annotations

import re
from pathlib import Path

SITE_CODE_RE = re.compile(r"^[A-Za-z0-9]{1,32}$")
LABEL_RE = re.compile(r"^[A-Za-z0-9 .%+()/,-]{1,100}$")


def validate_site_code(value: str) -> str:
    """Return a valid LAQN site code or raise ``ValueError``."""
    if not isinstance(value, str) or not SITE_CODE_RE.fullmatch(value):
        raise ValueError("Invalid site code")
    return value


def validate_label(value: str, *, field: str = "value") -> str:
    """Validate a short human-readable label (e.g. a pollutant name)."""
    if not isinstance(value, str) or not LABEL_RE.fullmatch(value):
        raise ValueError(f"Invalid {field}")
    return value


def parse_sort(sorting: str, columns) -> tuple[str, str]:
    """Parse a jTable ``jtSorting`` value against an explicit column allowlist.

    ``jtSorting`` has the form ``ColumnName ASC`` or ``ColumnName DESC``.
    Only real columns from the reflected table are accepted.
    """
    if not isinstance(sorting, str):
        raise ValueError("Invalid sort expression")
    parts = sorting.split()
    if len(parts) != 2:
        raise ValueError("Sort expression must be '<column> <ASC|DESC>'")
    column, direction = parts
    direction = direction.upper()
    if direction not in {"ASC", "DESC"}:
        raise ValueError("Sort direction must be ASC or DESC")
    if column not in columns:
        raise ValueError("Unknown sort column")
    return column, direction


def safe_path(base: str | Path, filename: str) -> Path:
    """Resolve ``filename`` inside ``base`` and reject traversal/absolute paths."""
    if not isinstance(filename, str) or not filename or "\x00" in filename:
        raise ValueError("Invalid filename")
    candidate = Path(filename)
    if candidate.is_absolute() or candidate.name != filename:
        raise ValueError("Invalid filename")

    base_path = Path(base).resolve()
    target = (base_path / candidate).resolve()
    if target.parent != base_path:
        raise ValueError("Invalid filename")
    return target


def list_files(directory: str | Path, suffix: str) -> list[str]:
    """List regular files in ``directory`` with the expected suffix."""
    base = Path(directory)
    if not base.is_dir():
        return []
    return sorted(
        path.name
        for path in base.iterdir()
        if path.is_file() and path.suffix.lower() == suffix.lower()
    )
