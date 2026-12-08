#!/usr/bin/python3

import logging
import configparser

import sqlalchemy as db
import pandas as pd

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet 

from datetime import datetime

class Report_lonaqn_activesitesnodata:
    def __init__(self, dbEngine, outFile):
        self.dbEngine = dbEngine
        self.outfile = outFile

    def runReport(self):
        qry = "select SiteCode from vw_lonaqn_getactivesensorsnodata"
        report_df = pd.read_sql(qry, con=self.dbEngine)

        pdf = SimpleDocTemplate(self.outfile, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [Paragraph("Lon AQN : Active Sites No Data Report", styles["Title"])]

        rows = [report_df.columns.tolist()] + report_df.astype(str).values.tolist()
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([ ("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ]))
        story.append(table)

        pdf.build(story)

if __name__ == '__main__':
    logging.basicConfig(filename='log/rl_lonaqn.log', level=logging.INFO)
    Config = configparser.ConfigParser()
    Config.read("project.ini")
    engine = db.create_engine(Config.get('MYSQLDB', 'CONNSTR'))
    outfilename = datetime.now().strftime("pdf/LonAQN_ActiveSitesNoDataReport_%Y%m%d_%H%M%S.pdf")
    Report_lonaqn_activesitesnodata( engine, outfilename ).runReport()
