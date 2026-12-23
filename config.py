"""Shared configuration for the AQI data pipeline.

All settings are read from environment variables. For local development
they can be placed in a ``.env`` file next to this module (see
``.env.example``); that file is gitignored and must never be committed.

``.env`` is the single source of truth for the loaders, the web app and the
tests. ``project.ini`` is no longer read by the application.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import sqlalchemy as db
from dotenv import load_dotenv
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parent

# Loading a local .env is a no-op when the file is absent (e.g. in CI).
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_BREATHE_URL_ROOT = "https://breathe-london-7x54d7qf.ew.gateway.dev/"
DEFAULT_LONAQN_URL_ROOT = "https://api.erg.ic.ac.uk/AirQuality/"


def _required(name: str) -> str:
    """Return a non-empty environment variable or fail with a clear message."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required setting {name!r}. "
            "Copy .env.example to .env and fill it in."
        )
    return value


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip() or str(default)
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc


def _url_root(name: str, default: str) -> str:
    value = os.getenv(name, default).strip() or default
    return value if value.endswith("/") else value + "/"


@dataclass(frozen=True)
class Config:
    breathe_url_root: str
    breathe_api_key: str
    lonaqn_url_root: str
    lonaqn_group_name: str
    lonaqn_format: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_database: str
    flask_host: str
    flask_port: int
    flask_debug: bool
    sql_echo: bool
    web_username: str
    web_password: str
    web_secret_key: str

    def database_url(self) -> URL:
        """Build a SQLAlchemy URL without putting the password in a log line."""
        return URL.create(
            "mysql+mysqlconnector",
            username=self.mysql_user,
            password=self.mysql_password,
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
        )

    def create_engine(self, echo: bool | None = None) -> db.Engine:
        """Create a pooled engine; SQL echo is off unless explicitly enabled."""
        return db.create_engine(
            self.database_url(),
            echo=self.sql_echo if echo is None else echo,
            pool_pre_ping=True,
            pool_recycle=3600,
        )

    @property
    def web_auth_enabled(self) -> bool:
        return bool(self.web_username or self.web_password)

    def safe_summary(self) -> str:
        """Connection description that is safe to log (never includes secrets)."""
        return (
            f"{self.mysql_user}@{self.mysql_host}:{self.mysql_port}/"
            f"{self.mysql_database}"
        )


@lru_cache(maxsize=1)
def get_config() -> Config:
    return Config(
        breathe_url_root=_url_root("BREATHE_URL_ROOT", DEFAULT_BREATHE_URL_ROOT),
        breathe_api_key=_required("BREATHE_API_KEY"),
        lonaqn_url_root=_url_root("LONAQN_URL_ROOT", DEFAULT_LONAQN_URL_ROOT),
        lonaqn_group_name=os.getenv("LONAQN_GROUP_NAME", "London").strip()
        or "London",
        lonaqn_format=os.getenv("LONAQN_FORMAT", "Json").strip() or "Json",
        mysql_host=os.getenv("MYSQL_HOST", "localhost").strip() or "localhost",
        mysql_port=_env_int("MYSQL_PORT", 3306),
        mysql_user=os.getenv("MYSQL_USER", "project").strip() or "project",
        mysql_password=_required("MYSQL_PASSWORD"),
        mysql_database=os.getenv("MYSQL_DATABASE", "airquality").strip()
        or "airquality",
        flask_host=os.getenv("FLASK_HOST", "127.0.0.1").strip()
        or "127.0.0.1",
#        flask_port=_env_int("FLASK_PORT", 8080),
        flask_port=_env_int("FLASK_PORT", 44300),
        flask_debug=_env_bool("FLASK_DEBUG", False),
        sql_echo=_env_bool("SQL_ECHO", False),
        web_username=os.getenv("WEB_USERNAME", "").strip(),
        web_password=os.getenv("WEB_PASSWORD", ""),
        web_secret_key=os.getenv("WEB_SECRET_KEY", "").strip(),
    )
