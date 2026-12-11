#!/usr/bin/python3
"""PDF report of active and inactive LAQN sites, with maps."""

from __future__ import annotations

import io
import logging
import sys
from datetime import datetime
from html import escape
from pathlib import Path

import folium
import pandas as pd
import PIL
from folium import DivIcon
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Table, TableStyle

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import get_config

logger = logging.getLogger(__name__)


def _add_markers(map_obj, report_df):
    for _, row in report_df.iterrows():
        latitude = row.get("Latitude")
        longitude = row.get("Longitude")
        if pd.isna(latitude) or pd.isna(longitude):
            continue
        location = [latitude, longitude]
        site_code = escape(str(row.get("SiteCode", "")))
        folium.Marker(location=location, popup=site_code).add_to(map_obj)
        folium.map.Marker(
            location=location,
            icon=DivIcon(
                icon_size=(30, 30),
                html=f'<div style="font-size: 8pt">{site_code}</div>',
            ),
        ).add_to(map_obj)


class Report_lonaqn_activeinactivesite:
    def __init__(self, dbEngine, outFile):
        self.dbEngine = dbEngine
        self.outfile = outFile

    def runReport(self):
        report_df_active = pd.read_sql(
            "select * from vw_lonaqn_activesites", con=self.dbEngine
        )
        report_df_inactive = pd.read_sql(
            "select * from vw_lonaqn_inactivesites", con=self.dbEngine
        )

        london_coords = [51.5074, -0.1278]
        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [Paragraph("Lon AQN : Sites Report", styles["Title"])]

        story.append(Paragraph("Active Sites", styles["Title"]))
        rows = [report_df_active.columns.tolist()] + (
            report_df_active.astype(str).values.tolist()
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

        london_map_active = folium.Map(
            location=london_coords,
            zoom_start=12,
            height=480,
            tiles="Esri.WorldGrayCanvas",
        )
        folium.Marker(
            location=london_coords,
            popup="Central London",
            tooltip="Click for more info",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(london_map_active)
        _add_markers(london_map_active, report_df_active)

        img_data = london_map_active._to_png(5)
        buf = io.BytesIO()
        img = PIL.Image.open(io.BytesIO(img_data))
        img.save(buf, "png")
        buf.seek(0)
        x, y = img.size
        story.append(Image(buf, x, y))

        story.append(Paragraph("Inactive Sites", styles["Title"]))
        rows = [report_df_inactive.columns.tolist()] + (
            report_df_inactive.astype(str).values.tolist()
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

        london_map_inactive = folium.Map(
            location=london_coords,
            zoom_start=12,
            height=480,
            tiles="Esri.WorldGrayCanvas",
        )
        folium.Marker(
            location=london_coords,
            popup="Central London",
            tooltip="Click for more info",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(london_map_inactive)
        _add_markers(london_map_inactive, report_df_inactive)

        img_data = london_map_inactive._to_png(5)
        buf = io.BytesIO()
        img = PIL.Image.open(io.BytesIO(img_data))
        img.save(buf, "png")
        buf.seek(0)
        x, y = img.size
        story.append(Image(buf, x, y))

        pdf.build(story)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    cfg = get_config()
    engine = cfg.create_engine()
    output_dir = PROJECT_ROOT / "pdf"
    output_dir.mkdir(exist_ok=True)
    outfilename = output_dir / datetime.now().strftime(
        "LonAQN_SitesReport_%Y%m%d_%H%M%S.pdf"
    )
    Report_lonaqn_activeinactivesite(engine, outfilename).runReport()
