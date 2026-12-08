#!/usr/bin/python3

import io
import logging
import configparser

import sqlalchemy as db
import pandas as pd

import PIL

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet 

from ml_lonaqn_testplot import Chart_lonaqn_testplot

from datetime import datetime

class Report_lonaqn_testplot:
    def __init__(self, dbEngine, outFile, site='BX2', species='Nitric Oxide'):
        self.dbEngine = dbEngine
        self.outfile = outFile
        self.site = site
        self.species = species

    def runReport(self):
        qry = "select * from lonaqn_sensordata_staging where SiteCode = :site AND Species = :species order by MeasurementDateGMT"
        report_df = pd.read_sql(db.text(qry), con=self.dbEngine, params={"site": self.site, "species": self.species})

        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [Paragraph("Lon AQN : " + self.site + " - " + self.species, styles["Title"])]

        story.append( Paragraph("Active Sites", styles["Title"]) )
        rows = [report_df.columns.tolist()] + report_df.astype(str).values.tolist()
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([ ("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ]))
        story.append(table)

        buf = io.BytesIO()
        Chart_lonaqn_testplot( self.dbEngine, buf, self.site, self.species ).genChart(report_df)
        buf.seek(0)

        img = PIL.Image.open(buf)
        img.load()
        x, y = img.size
        buf.seek(0)
        story.append( Image(buf, x , y ) )

        pdf.build(story)

if __name__ == '__main__':
    logging.basicConfig(filename='log/rl_lonaqn.log', level=logging.INFO)
    Config = configparser.ConfigParser()
    Config.read("project.ini")
    engine = db.create_engine(Config.get('MYSQLDB', 'CONNSTR'))
    outfilename = datetime.now().strftime("pdf/LonAQN_TestPlot_%Y%m%d_%H%M%S.pdf")
    Report_lonaqn_testplot( engine, outfilename ).runReport()
