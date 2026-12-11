#!/usr/bin/python3
"""PDF report of active LAQN sites whose readings are all empty."""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import get_config

logger = logging.getLogger(__name__)


class Report_lonaqn_activesitesnodata:
    def __init__(self, dbEngine, outFile):
        self.dbEngine = dbEngine
        self.outfile = outFile

    def runReport(self):
        report_df = pd.read_sql(
            "select SiteCode from vw_lonaqn_getactivesensorsnodata",
            con=self.dbEngine,
        )

        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(
                "Lon AQN : Active Sites No Data Report", styles["Title"]
            )
        ]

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
        pdf.build(story)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    cfg = get_config()
    engine = cfg.create_engine()
    output_dir = PROJECT_ROOT / "pdf"
    output_dir.mkdir(exist_ok=True)
    outfilename = output_dir / datetime.now().strftime(
        "LonAQN_ActiveSitesNoDataReport_%Y%m%d_%H%M%S.pdf"
    )
    Report_lonaqn_activesitesnodata(engine, outfilename).runReport()
