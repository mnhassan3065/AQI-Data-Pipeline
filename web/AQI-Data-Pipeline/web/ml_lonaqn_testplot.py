#!/usr/bin/python3
"""Render a simple hourly chart for one LAQN site and pollutant."""

from __future__ import annotations

import io
import logging
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("agg")
import matplotlib.pyplot as plt
import pandas as pd
import PIL
import sqlalchemy as db

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import get_config

logger = logging.getLogger(__name__)


class Chart_lonaqn_testplot:
    def __init__(self, dbEngine, outFile, site="BX2", species="Nitric Oxide"):
        self.dbEngine = dbEngine
        self.outfile = outFile
        self.site = site
        self.species = species

    def genChart(self, chart_df=None):
        if chart_df is None:
            query = (
                "select * from lonaqn_sensordata_staging "
                "where SiteCode = :site AND Species = :species "
                "order by MeasurementDateGMT"
            )
            chart_df = pd.read_sql(
                db.text(query),
                con=self.dbEngine,
                params={"site": self.site, "species": self.species},
            )

        chart_df["MeasurementDateGMT"] = pd.to_datetime(
            chart_df["MeasurementDateGMT"]
        )
        fig, axs = plt.subplots(figsize=(8, 6))
        chart_df.groupby(chart_df["MeasurementDateGMT"].dt.hour)["Data"].mean().plot(
            kind="bar", rot=0, ax=axs
        )
        plt.xlabel("Time")
        plt.ylabel(self.species)

        fig.savefig(self.outfile, format="png", bbox_inches="tight")
        self.outfile.seek(0)

        img = PIL.Image.open(self.outfile)
        img.load()
        self.outfile.seek(0)

        plt.close(fig)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    cfg = get_config()
    engine = cfg.create_engine()
    outfilename = datetime.now().strftime("png/LonAQN_TestPlot_%Y%m%d_%H%M%S.png")
    buf = io.BytesIO()
    Chart_lonaqn_testplot(engine, buf).genChart()
    with open(outfilename, "wb") as file:
        file.write(buf.getvalue())
