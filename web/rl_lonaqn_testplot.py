#!/usr/bin/python3
"""PDF report containing a table and chart for one LAQN site/pollutant."""

from __future__ import annotations

import io
import logging
import sys
from datetime import datetime
from html import escape
from pathlib import Path

import pandas as pd
import PIL
import sqlalchemy as db
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Table, TableStyle

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_lonaqn_testplot import Chart_lonaqn_testplot

from config import get_config

logger = logging.getLogger(__name__)


class Report_lonaqn_testplot:
    def __init__(self, dbEngine, outFile, site="BX2", species="Nitric Oxide"):
        self.dbEngine = dbEngine
        self.outfile = outFile
        self.site = site
        self.species = species

    def runReport(self):
        query = (
            "select * from lonaqn_sensordata_staging "
            "where SiteCode = :site AND Species = :species "
            "order by MeasurementDateGMT"
        )
        report_df = pd.read_sql(
            db.text(query),
            con=self.dbEngine,
            params={"site": self.site, "species": self.species},
        )

        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        title = escape(f"Lon AQN : {self.site} - {self.species}")
        story = [Paragraph(title, styles["Title"])]
        story.append(Paragraph("Readings", styles["Title"]))

        rows = [report_df.columns.tolist()] + (
            report_df.astype(str).values.tolist()
        )
        table = Table(rows, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ]
            )
        )
        story.append(table)

        buf = io.BytesIO()
        Chart_lonaqn_testplot(
            self.dbEngine, buf, self.site, self.species
        ).genChart(report_df)
        buf.seek(0)

        img = PIL.Image.open(buf)
        img.load()
        x, y = img.size
        buf.seek(0)
        story.append(Image(buf, x, y))

        pdf.build(story)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    cfg = get_config()
    engine = cfg.create_engine()
    output_dir = PROJECT_ROOT / "pdf"
    output_dir.mkdir(exist_ok=True)
    outfilename = output_dir / datetime.now().strftime(
        "LonAQN_TestPlot_%Y%m%d_%H%M%S.pdf"
    )
    Report_lonaqn_testplot(engine, outfilename).runReport()
