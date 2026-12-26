""" 
AQI Data Pipeline : Fetch Branch - Config Reader

Config Parameters are stored in 'config.txt'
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
load_dotenv(PROJECT_ROOT / "config.txt")

DEFAULT_BREATHE_URL_ROOT = "https://breathe-london-7x54d7qf.ew.gateway.dev/"
DEFAULT_LONAQN_URL_ROOT = "https://api.erg.ic.ac.uk/AirQuality/"


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required setting {name!r}. "
            "Please add to config.txt"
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
    mysql_database: str
    sql_echo: bool

    def database_url(self) -> URL:
        """Build a SQLAlchemy URL without password (we are using SSL)."""
        return URL.create(
            "mysql+mysqlconnector",
            username=self.mysql_user,
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
        )

    def database_ssl_args(self):
        """Return Structure for SSL Cert / CA for MySQL Client Access."""
        return {'ssl_cert':'./mysql_ssl/client-cert.pem',
                 'ssl_key':'./mysql_ssl/client-key.pem',
                  'ssl_ca':'./mysql_ssl/ca.pem'}

    def create_engine(self, echo: bool | None = None) -> db.Engine:
        """Create a pooled engine: SQL echo is off (but can be enabled)."""
        return db.create_engine(
            self.database_url(),
            connect_args=self.database_ssl_args(),
            echo=self.sql_echo if echo is None else echo,
            pool_pre_ping=True,
            pool_recycle=3600,
        )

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
        mysql_database=os.getenv("MYSQL_DATABASE", "airquality").strip(),
        sql_echo=_env_bool("SQL_ECHO", False),
    )
