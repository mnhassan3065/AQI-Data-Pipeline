from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import breathe
import breathe_sensordata
import common
import lonaqn
import pytest
import security
import sqlalchemy as db

import config
from database.render_sql import render, sql_identifier, sql_string

ENV_KEYS = (
    "BREATHE_API_KEY",
    "BREATHE_URL_ROOT",
    "LONAQN_URL_ROOT",
    "LONAQN_GROUP_NAME",
    "LONAQN_FORMAT",
    "MYSQL_HOST",
    "MYSQL_PORT",
    "MYSQL_USER",
    "MYSQL_PASSWORD",
    "MYSQL_DATABASE",
    "FLASK_HOST",
    "FLASK_PORT",
    "FLASK_DEBUG",
    "SQL_ECHO",
    "WEB_USERNAME",
    "WEB_PASSWORD",
    "WEB_SECRET_KEY",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    config.get_config.cache_clear()
    yield
    config.get_config.cache_clear()


def _cfg(**overrides):
    values = {
        "breathe_url_root": "https://breathe.test/",
        "breathe_api_key": "key",
        "lonaqn_url_root": "https://laqn.test/",
        "lonaqn_group_name": "London",
        "lonaqn_format": "Json",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _mock_session(response_json):
    session = MagicMock()
    session.__enter__.return_value = session
    session.__exit__.return_value = False
    session.get.return_value.json.return_value = response_json
    return session


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def test_config_requires_api_key(monkeypatch):
    monkeypatch.setenv("MYSQL_PASSWORD", "pw")
    with pytest.raises(RuntimeError, match="BREATHE_API_KEY"):
        config.get_config()


def test_config_requires_db_password(monkeypatch):
    monkeypatch.setenv("BREATHE_API_KEY", "key")
    with pytest.raises(RuntimeError, match="MYSQL_PASSWORD"):
        config.get_config()


def test_config_normalises_urls_and_hides_password(monkeypatch):
    monkeypatch.setenv("BREATHE_API_KEY", "key")
    monkeypatch.setenv("MYSQL_PASSWORD", "secret")
    monkeypatch.setenv("BREATHE_URL_ROOT", "https://breathe.test")
    monkeypatch.setenv("LONAQN_URL_ROOT", "https://laqn.test")

    cfg = config.get_config()

    assert cfg.breathe_url_root == "https://breathe.test/"
    assert cfg.lonaqn_url_root == "https://laqn.test/"
    assert cfg.database_url().password == "secret"
    assert "secret" not in cfg.safe_summary()
    assert cfg.flask_host == "127.0.0.1"
    assert cfg.flask_port == 8080
    assert cfg.sql_echo is False


def test_config_reads_web_auth_settings(monkeypatch):
    monkeypatch.setenv("BREATHE_API_KEY", "key")
    monkeypatch.setenv("MYSQL_PASSWORD", "secret")
    monkeypatch.setenv("WEB_USERNAME", "admin")
    monkeypatch.setenv("WEB_PASSWORD", "web-secret")
    monkeypatch.setenv("WEB_SECRET_KEY", "csrf-secret")

    cfg = config.get_config()

    assert cfg.web_auth_enabled is True
    assert cfg.web_username == "admin"
    assert cfg.web_password == "web-secret"
    assert cfg.web_secret_key == "csrf-secret"


# ---------------------------------------------------------------------------
# Breathe loaders
# ---------------------------------------------------------------------------


def test_fetch_sensors_rejects_non_list(monkeypatch):
    session = _mock_session({"unexpected": True})
    monkeypatch.setattr(breathe.requests, "Session", lambda: session)

    with pytest.raises(ValueError, match="JSON list"):
        breathe.fetch_sensors(_cfg())

    assert session.get.call_args.kwargs["timeout"] == (5, 30)


def test_transform_parses_dates_and_skips_invalid():
    sensors = [
        {
            "SiteCode": "A",
            "InstallationCode": "I1",
            "StartDate": "2024-01-02T03:04:05Z",
            "EndDate": None,
        },
        {"InstallationCode": "I2"},
        {"SiteCode": "B"},
    ]

    rows = breathe.transform(sensors)

    assert len(rows) == 1
    assert rows[0]["StartDate"] == datetime(2024, 1, 2, 3, 4, 5)
    assert rows[0]["EndDate"] is None


def test_load_replaces_snapshot(tmp_path):
    engine = db.create_engine(f"sqlite:///{tmp_path / 'breathe.db'}")
    breathe.load(engine, [{"SiteCode": "A", "InstallationCode": "I1"}])
    breathe.load(engine, [{"SiteCode": "B", "InstallationCode": "I2"}])

    with engine.connect() as conn:
        rows = conn.execute(db.text("select SiteCode from breathe_staging")).scalars().all()

    assert rows == ["B"]


def test_fetch_sensordata_rejects_non_list(monkeypatch):
    session = _mock_session({"unexpected": True})
    monkeypatch.setattr(breathe_sensordata.requests, "Session", lambda: session)

    with pytest.raises(ValueError, match="JSON list"):
        breathe_sensordata.fetch_sensordata(_cfg())


def test_transform_sensordata_parses_and_skips_incomplete():
    records = [
        {
            "SiteCode": "A",
            "Species": "NO2",
            "DateTime": "2024-01-02T03:04:05Z",
            "ScaledValue": 1.5,
        },
        {"SiteCode": "A", "Species": "NO2"},
        {"SiteCode": "B", "Species": "NO2", "DateTime": "not-a-date"},
    ]

    rows = breathe_sensordata.transform(records)

    assert len(rows) == 1
    assert rows[0]["DateTime"] == datetime(2024, 1, 2, 3, 4, 5)
    assert rows[0]["ScaledValue"] == 1.5


def test_lonaqn_transform_parses_dates():
    sites = [
        {
            "SiteCode": "MY1",
            "DateOpened": "2020-01-02 03:04:05",
            "DateClosed": None,
        }
    ]

    rows = lonaqn.transform(sites)

    assert len(rows) == 1
    assert rows[0]["DateOpened"] == datetime(2020, 1, 2, 3, 4, 5)
    assert rows[0]["DateClosed"] is None


# ---------------------------------------------------------------------------
# Shared validation helpers
# ---------------------------------------------------------------------------


def test_common_helpers():
    assert common.normalize_keys({"@a": {"@b": 1}}) == {"a": {"b": 1}}
    assert common.parse_timestamp("2024-01-02T03:04:05Z") == datetime(
        2024, 1, 2, 3, 4, 5
    )
    assert common.validate_date("01-02-2024") == "01-02-2024"
    assert common.validate_site_code("MY1") == "MY1"

    with pytest.raises(ValueError):
        common.validate_date("2024-02-01")
    with pytest.raises(ValueError):
        common.validate_site_code("MY1; rm -rf /")


def test_security_parse_sort_uses_allowlist():
    assert security.parse_sort("SiteCode ASC", ["SiteCode"]) == ("SiteCode", "ASC")
    assert security.parse_sort("DateTime DESC", ["DateTime"]) == (
        "DateTime",
        "DESC",
    )

    with pytest.raises(ValueError):
        security.parse_sort("SiteCode; DROP TABLE x", ["SiteCode"])
    with pytest.raises(ValueError):
        security.parse_sort("Unknown ASC", ["SiteCode"])
    with pytest.raises(ValueError):
        security.parse_sort("SiteCode SIDEWAYS", ["SiteCode"])


def test_security_safe_path_rejects_traversal(tmp_path):
    assert security.safe_path(tmp_path, "report.pdf") == tmp_path / "report.pdf"

    for bad in ("../secret", "/etc/passwd", "sub/report.pdf", "", "a\x00b"):
        with pytest.raises(ValueError):
            security.safe_path(tmp_path, bad)


def test_security_labels():
    assert security.validate_site_code("MY1") == "MY1"
    assert security.validate_label("PM2.5 Particulate") == "PM2.5 Particulate"

    with pytest.raises(ValueError):
        security.validate_site_code("MY1; rm -rf /")
    with pytest.raises(ValueError):
        security.validate_label("<script>alert(1)</script>")


# ---------------------------------------------------------------------------
# SQL rendering
# ---------------------------------------------------------------------------


def test_render_sql_escapes_literals_and_identifiers(tmp_path):
    template = tmp_path / "template.sql"
    template.write_text("%(user)s %(password)s %(database)s")

    rendered = render(str(template), "u'x", "p\\w", "db`x")

    assert rendered == "'u''x' 'p\\\\w' `db``x`"
    assert sql_string("a'b\\c") == "'a''b\\\\c'"
    assert sql_identifier("a`b") == "`a``b`"
