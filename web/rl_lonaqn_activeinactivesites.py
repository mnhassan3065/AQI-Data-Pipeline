#!/usr/bin/python3

import sys
import logging
import configparser

import sqlalchemy as db
import pandas as pd

import io
import folium
from folium import DivIcon

import math
import PIL
import selenium

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet 
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import inch

from datetime import datetime

class Report_lonaqn_activeinactivesite:
    def __init__(self, dbEngine, outFile):
        self.dbEngine = dbEngine
        self.outfile = outFile

    def runReport(self):
        qry_active = "select * from vw_lonaqn_activesites"
        report_df_active = pd.read_sql(qry_active, con=self.dbEngine)

        qry_inactive = "select * from vw_lonaqn_inactivesites"
        report_df_inactive = pd.read_sql(qry_inactive, con=self.dbEngine)

        london_coords = [51.5074, -0.1278]

        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [Paragraph("Lon AQN : Sites Report", styles["Title"])]

        story.append( Paragraph("Active Sites", styles["Title"]) )
        rows = [report_df_active.columns.tolist()] + report_df_active.astype(str).values.tolist()
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([ ("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ]))
        story.append(table)

        london_map_active = folium.Map(location=london_coords, zoom_start=12, height=480, tiles="Esri.WorldGrayCanvas")

        folium.Marker(
            location=london_coords,
            popup="Central London",
            tooltip="Click for more info",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(london_map_active)

        for i in range(0, len(report_df_active)):
            if not(math.isnan(report_df_active.iloc[i]['Latitude']) or math.isnan(report_df_active.iloc[i]['Longitude'])):
                folium.Marker(
                    location=[report_df_active.iloc[i]['Latitude'], report_df_active.iloc[i]['Longitude']],
                    popup=report_df_active.iloc[i]['SiteCode'],
                ).add_to(london_map_active)

                folium.map.Marker(
                    location=[report_df_active.iloc[i]['Latitude'], report_df_active.iloc[i]['Longitude']],
                    icon=DivIcon(
                        icon_size=(30,30),
                        html=f'<div style="font-size: 8pt">%s</div>' % str(report_df_active.iloc[i]['SiteCode'])
                    )
                ).add_to(london_map_active)
 
        img_data = london_map_active._to_png(5)
        buf = io.BytesIO()
        img = PIL.Image.open(io.BytesIO(img_data))
        img.save(buf, 'png')
        buf.seek(0)
        x, y = img.size
        rlimg = Image(buf, x , y )

        story.append(rlimg)

        story.append( Paragraph("Inactive Sites", styles["Title"]) )
        rows = [report_df_inactive.columns.tolist()] + report_df_inactive.astype(str).values.tolist()
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([ ("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ]))
        story.append(table)

        london_map_inactive = folium.Map(location=london_coords, zoom_start=12, height=480, tiles="Esri.WorldGrayCanvas")

        folium.Marker(
            location=london_coords,
            popup="Central London",
            tooltip="Click for more info",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(london_map_inactive)

        for i in range(0, len(report_df_inactive)):
            if not(math.isnan(report_df_inactive.iloc[i]['Latitude']) or math.isnan(report_df_inactive.iloc[i]['Longitude'])):
                folium.Marker(
                    location=[report_df_inactive.iloc[i]['Latitude'], report_df_inactive.iloc[i]['Longitude']],
                    popup=report_df_inactive.iloc[i]['SiteCode'],
                ).add_to(london_map_inactive)

                folium.map.Marker(
                    location=[report_df_inactive.iloc[i]['Latitude'], report_df_inactive.iloc[i]['Longitude']],
                    icon=DivIcon(
                        icon_size=(30,30),
                        html=f'<div style="font-size: 8pt">%s</div>' % str(report_df_inactive.iloc[i]['SiteCode'])
                    )
                ).add_to(london_map_inactive)

        img_data = london_map_inactive._to_png(5)

        buf = io.BytesIO()
        img = PIL.Image.open(io.BytesIO(img_data))
        img.save(buf, 'png')
        buf.seek(0)
        x, y = img.size
        rlimg = Image(buf, x , y )

        story.append(rlimg)

        pdf.build(story)

if __name__ == '__main__':
    logging.basicConfig(filename='log/rl_lonaqn.log', level=logging.INFO)
    Config = configparser.ConfigParser()
    Config.read("project.ini")
    engine = db.create_engine(Config.get('MYSQLDB', 'CONNSTR'))
    outfilename = datetime.now().strftime("pdf/LonAQN_SitesReport_%Y%m%d_%H%M%S.pdf")
    Report_lonaqn_activeinactivesite( engine, outfilename ).runReport()
