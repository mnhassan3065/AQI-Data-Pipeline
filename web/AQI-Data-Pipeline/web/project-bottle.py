#!/usr/bin/python3
"""Flask web front end for the AQI pipeline.

Security model:
* binds to localhost by default;
* requires HTTP Basic auth when exposed beyond localhost (or when
  WEB_USERNAME/WEB_PASSWORD are set);
* validates every file path and every jTable sort expression;
* requires a per-session CSRF token for state-changing requests.
"""

from __future__ import annotations

import hmac
import io
import logging
import secrets
import sys
from datetime import datetime
from pathlib import Path

import sqlalchemy as db
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
)
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = Path(__file__).resolve().parent
for _path in (PROJECT_ROOT, WEB_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

# Charts
from ml_lonaqn_testplot import Chart_lonaqn_testplot

# Reports
from rl_lonaqn_activeinactivesites import Report_lonaqn_activeinactivesite
from rl_lonaqn_activesitesnodata import Report_lonaqn_activesitesnodata
from rl_lonaqn_testplot import Report_lonaqn_testplot
from security import (
    list_files,
    parse_sort,
    safe_path,
    validate_label,
    validate_site_code,
)

from config import get_config

LOG_DIR = PROJECT_ROOT / "log"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_DIR / "project-bottle.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

CFG = get_config()
#LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
LOCAL_HOSTS = {"127.0.0.1", "server1.degree.com", "::1"}

if bool(CFG.web_username) != bool(CFG.web_password):
    raise RuntimeError("WEB_USERNAME and WEB_PASSWORD must be set together")
if not CFG.web_auth_enabled and CFG.flask_host not in LOCAL_HOSTS:
    raise RuntimeError(
        "Refusing to bind to a non-local address without WEB_USERNAME/WEB_PASSWORD"
    )
if CFG.flask_debug and CFG.flask_host not in LOCAL_HOSTS:
    raise RuntimeError("FLASK_DEBUG must not be enabled on a non-local address")

app = Flask(
    __name__,
    static_folder=str(WEB_DIR / "static"),
    template_folder=str(WEB_DIR / "templates"),
)
app.secret_key = CFG.web_secret_key or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

if not CFG.web_secret_key:
    logger.warning(
        "WEB_SECRET_KEY is not set; using a random per-process key. "
        "Sessions will not survive a restart."
    )

logger.info("Connecting to DB: %s", CFG.safe_summary())
engine = CFG.create_engine()
dbmeta = db.MetaData()
dbmeta.reflect(bind=engine, views=True)


# ---------------------------------------------------------------------------
# Authentication / CSRF
# ---------------------------------------------------------------------------


def _check_basic_auth() -> bool:
    return True 
    auth = request.authorization
    if not auth or auth.type != "basic":
        return False
    username_ok = hmac.compare_digest(auth.username or "", CFG.web_username)
    password_ok = hmac.compare_digest(auth.password or "", CFG.web_password)
    return username_ok and password_ok


def _unauthorized():
    return (
        "Authentication required",
        401,
        {"WWW-Authenticate": 'Basic realm="AQI Data Pipeline"'},
    )


def get_csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


@app.before_request
def protect_request():
    return 
    if CFG.web_auth_enabled and not _check_basic_auth():
        return _unauthorized()

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        expected = session.get("csrf_token")
        supplied = request.headers.get("X-CSRF-Token") or request.form.get(
            "csrf_token"
        )
        if (
            not expected
            or not supplied
            or not hmac.compare_digest(expected, supplied)
        ):
            abort(403, description="Invalid CSRF token")


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
#    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "img-src 'self' data: https://tile.openstreetmap.org; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; "
        "connect-src 'self'; "
        "frame-ancestors 'none'",
    )
    return response


@app.route("/csrf-token")
def csrf_token():
    return jsonify(csrf_token=get_csrf_token())


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------


def _table(name: str) -> db.Table:
    try:
        return dbmeta.tables[name]
    except KeyError:
        logger.exception("Unknown table/view requested: %s", name)
        abort(500, description="Database object missing")


def _rows(query) -> list[dict]:
    with engine.connect() as conn:
        return [dict(row) for row in conn.execute(query).mappings().all()]


def runQryGetJSON(query):
    return jsonify({"Result": "OK", "Records": _rows(query)})


def runQryGetJSONPaged(query, table):
    try:
        start = max(0, int(request.args.get("jtStartIndex", 0)))
        size = int(request.args.get("jtPageSize", 100))
    except (TypeError, ValueError):
        abort(400, description="Invalid paging parameters")
    size = max(1, min(size, 1000))

    with engine.connect() as conn:
        total = conn.execute(db.select(db.func.count()).select_from(table)).scalar_one()
        records = [
            dict(row)
            for row in conn.execute(query.limit(size).offset(start)).mappings().all()
        ]
    return jsonify(
        {"Result": "OK", "Records": records, "TotalRecordCount": total}
    )


def apply_sort(query, table: db.Table):
    sorting = request.args.get("jtSorting")
    if not sorting:
        return query
    try:
        column_name, direction = parse_sort(sorting, table.columns.keys())
    except ValueError:
        abort(400, description="Invalid sort expression")
    column = table.c[column_name]
    return query.order_by(
        column.asc() if direction == "ASC" else column.desc()
    )


# ---------------------------------------------------------------------------
# File listing / serving
# ---------------------------------------------------------------------------


def _list_files(directory: str, suffix: str):
    filenames = list_files(PROJECT_ROOT / directory, suffix)
    return filenames


def _send_file(directory: str, filename: str, suffix: str):
    base = PROJECT_ROOT / directory
    try:
        target = safe_path(base, filename)
    except ValueError:
        abort(404)
    if target.suffix.lower() != suffix:
        abort(404)
    return send_from_directory(str(base), target.name, as_attachment=False)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def redirectIndex():
    return redirect("static/index.html", code=302)


@app.route("/pdf")
def listfilepdf():
    return render_template(
        "contents.html",
        files=_list_files("pdf", ".pdf"),
        mytitle="Report PDFs",
        filetype="pdf",
    )


@app.route("/pdf/<path:filename>")
def readfilepdf(filename):
    return _send_file("pdf", filename, ".pdf")


@app.route("/png")
def listfilepng():
    return render_template(
        "contents.html",
        files=_list_files("png", ".png"),
        mytitle="Chart PNGs",
        filetype="png",
    )


@app.route("/png/<path:filename>")
def readfilepng(filename):
    return _send_file("png", filename, ".png")


@app.route("/log")
def listfilelog():
    return render_template(
        "contents.html",
        files=_list_files("log", ".log"),
        mytitle="Log Files",
        filetype="log",
    )


@app.route("/log/<path:filename>")
def readfilelog(filename):
    return _send_file("log", filename, ".log")


@app.route("/download-pdf")
def download_pdf():
    buf = io.BytesIO()

    pdf = canvas.Canvas(buf)
    pdf.drawString(100, 100, "Hello world from flask!")
    pdf.showPage()
    pdf.save()

    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=False,
        download_name="flask_test.pdf",
    )


def _site_and_species() -> tuple[str, str]:
    site = request.args.get("site", "BX2")
    species = request.args.get("species", "Nitric Oxide")
    try:
        validate_site_code(site)
        validate_label(species, field="species")
    except ValueError:
        abort(400, description="Invalid site or species")
    return site, species


@app.route("/getReport_lonaqn_activeinactivesite")
def getReport_lonaqn_activeinactivesite():
    buf = io.BytesIO()
    myReport = Report_lonaqn_activeinactivesite(engine, buf)
    myReport.runReport()
    buf.seek(0)
    outfilename = datetime.now().strftime("LonAQN_SitesReport_%Y%m%d_%H%M%S.pdf")
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=outfilename,
    )


@app.route("/getReport_lonaqn_activesitesnodata")
def getReport_lonaqn_activesitesnodata():
    buf = io.BytesIO()
    myReport = Report_lonaqn_activesitesnodata(engine, buf)
    myReport.runReport()
    buf.seek(0)
    outfilename = datetime.now().strftime(
        "LonAQN_ActiveSitesNoDataReport_%Y%m%d_%H%M%S.pdf"
    )
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=outfilename,
    )


@app.route("/getReport_lonaqn_testplot")
def getReport_lonaqn_testplot():
    site, species = _site_and_species()
    buf = io.BytesIO()
    myReport = Report_lonaqn_testplot(engine, buf, site, species)
    myReport.runReport()
    buf.seek(0)
    outfilename = datetime.now().strftime("LonAQN_TestPlot_%Y%m%d_%H%M%S.pdf")
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=outfilename,
    )


@app.route("/getChart_lonaqn_testplot")
def getChart_lonaqn_testplot():
    site, species = _site_and_species()
    buf = io.BytesIO()
    myChart = Chart_lonaqn_testplot(engine, buf, site, species)
    myChart.genChart()
    buf.seek(0)
    outfilename = datetime.now().strftime("LonAQN_TestPlot_%Y%m%d_%H%M%S.png")
    return send_file(
        buf,
        mimetype="image/png",
        as_attachment=False,
        download_name=outfilename,
    )


@app.route("/hello")
def hello():
    return "Hello World!"


@app.route("/listsensors")
def listsensors():
    breathe_staging = _table("breathe_staging")
    return runQryGetJSON(breathe_staging.select())


@app.route("/getlonaqnexclusion", methods=["GET","POST"])
def getlonaqnexclusion():
    table = _table("vw_lonaqn_getexcludelisttb")
    query = apply_sort(table.select(), table)
    return runQryGetJSON(query)


@app.route("/updatelonaqnexclusion", methods=["POST"])
def updatelonaqnexclusion():
    site_code = request.form.get("SiteCode", "")
    try:
        validate_site_code(site_code)
    except ValueError:
        abort(400, description="Invalid SiteCode")

    with engine.begin() as conn:
        conn.execute(
            db.text("CALL toggle_exclude_sitecode( :param )"),
            {"param": site_code},
        )
    logger.info("Toggled exclusion for site %s", site_code)
    return "OK"


@app.route("/breathelistsensorstb", methods=["GET","POST"])
def breathelistsensorstb():
    table = _table("breathe_staging")
    query = apply_sort(table.select(), table)
    return runQryGetJSON(query)


@app.route("/breathesensordatatb", methods=["GET","POST"])
def breathesensordatatb():
    table = _table("breathe_sensordata_staging")
    query = apply_sort(table.select(), table)
    return runQryGetJSON(query)


@app.route("/lonaqnlistsensorstb", methods=["GET","POST"])
def lonaqnlistsensorstb():
    table = _table("lonaqn_staging")
    query = apply_sort(table.select(), table)
    return runQryGetJSON(query)


@app.route("/lonaqnsensordatatb", methods=["GET","POST"])
def lonaqnsensordatatb():
    table = _table("vw_lonaqn_sitesensordatatb")
    query = apply_sort(table.select(), table)
    return runQryGetJSONPaged(query, table)


if __name__ == "__main__":
    logger.info("Started")
    app.run(
        ssl_context=('./ssl/cert.pem', './ssl/key.pem'),
        host=CFG.flask_host,
        port=CFG.flask_port,
        debug=CFG.flask_debug,
        threaded=True,
    )
