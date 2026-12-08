#!/usr/bin/python3

import io
import logging
import configparser
import json
import re
import os

from bottle import route, run
from flask import Flask, jsonify, request, send_file, redirect, render_template, send_from_directory
from reportlab.pdfgen import canvas

import sqlalchemy as db
from sqlalchemy import desc

#from marshmallow_sqlalchemy import SQLAlchemySchema, auto_field

from datetime import datetime

# Charts
from ml_lonaqn_testplot import Chart_lonaqn_testplot

# Reports
from rl_lonaqn_activeinactivesites import Report_lonaqn_activeinactivesite
from rl_lonaqn_activesitesnodata import Report_lonaqn_activesitesnodata
from rl_lonaqn_testplot import Report_lonaqn_testplot


app = Flask(__name__)

logger = logging.getLogger(__name__)
logging.basicConfig(filename='log/project-bottle.log', level=logging.INFO)

Config = configparser.ConfigParser()

logging.info('Reading config file...')
Config.read("project.ini")

mysqldbconnstring = Config.get('MYSQLDB', 'CONNSTR')

logging.info("Attempting to connect to db...")

engine = db.create_engine(mysqldbconnstring, echo=True)

dbconn = engine.connect()
dbmeta = db.MetaData()
dbmeta.reflect(bind=engine, views=True)

def runQryGetJSON(qry):
    results = dbconn.execute(qry).mappings().all()
    results_dict = [dict(r) for r in results]
    results_json = jsonify(json_list = results_dict)
    results_out = { "Result":"OK", "Records":  "" }
    results_out["Records"] = results_dict
    return jsonify(results_out)

def runQryGetJSONPaged(qry, table):
    start = int(request.args.get('jtStartIndex', 0))
    size = int(request.args.get('jtPageSize', 100))
    total = dbconn.execute(db.select(db.func.count()).select_from(table)).scalar()
    results = dbconn.execute(qry.limit(size).offset(start)).mappings().all()
    results_dict = [dict(r) for r in results]
    return jsonify({ "Result":"OK", "Records": results_dict, "TotalRecordCount": total })

@app.route('/')
def redirectIndex():
    return redirect("static/index.html", code=302)

@app.route('/pdf')
def listfilepdf():
    filenames=os.listdir('pdf')
    return render_template('contents.html', files=filenames, mytitle='Report PDFs', filetype='pdf')

@app.route('/pdf/<path:filename>')
def readfilepdf(filename):
    return readfile(filename)

@app.route('/png')
def listfilepng():
    filenames=os.listdir('png')
    return render_template('contents.html', files=filenames, mytitle='Chart PNGs', filetype='png')

@app.route('/png/<path:filename>')
def readfilepng(filename):
    return readfile(filename)

@app.route('/log')
def listfilelog():
    filenames=os.listdir('log')
    return render_template('contents.html', files=filenames, mytitle='Log Files', filetype='log')

@app.route('/log/<path:filename>')
def readfilelog(filename):
    return readfile(filename)

def readfile(filename):
    filenoext, fileext = os.path.splitext(filename)

    fileext = fileext[1:]

    print(' FileExt = ' + fileext )
    print(' Path: ' + os.path.abspath('./' + fileext) )

    return send_from_directory(os.path.abspath('./' + fileext), filename, as_attachment=False)


@app.route('/download-pdf')
def download_pdf():
    buf = io.BytesIO()

    p = canvas.Canvas(buf)
    p.drawString(100, 100, "Hello world from flask!")
    p.showPage()
    p.save()

    buf.seek(0)

    return send_file(
        buf,
        mimetype='application/pdf',
        as_attachment=False,
        download_name='flask_test.pdf'
    )

@app.route('/getReport_lonaqn_activeinactivesite')
def getReport_lonaqn_activeinactivesite():
    buf = io.BytesIO()

    myReport = Report_lonaqn_activeinactivesite( engine, buf )
    myReport.runReport()

    buf.seek(0)

    outfilename = datetime.now().strftime("LonAQN_SitesReport_%Y%m%d_%H%M%S.pdf")

    return send_file(
        buf,
        mimetype='application/pdf',
        as_attachment=False,
        download_name=outfilename
    )

@app.route('/getReport_lonaqn_activesitesnodata')
def getReport_lonaqn_activesitesnodata():
    buf = io.BytesIO()

    myReport = Report_lonaqn_activesitesnodata( engine, buf )
    myReport.runReport()
    
    buf.seek(0)

    outfilename = datetime.now().strftime("LonAQN_ActiveSitesNoDataReport_%Y%m%d_%H%M%S.pdf")
    
    return send_file(
        buf,
        mimetype='application/pdf',
        as_attachment=False,
        download_name=outfilename
    )

@app.route('/getReport_lonaqn_testplot')
def getReport_lonaqn_testplot():
    buf = io.BytesIO()

    myReport = Report_lonaqn_testplot( engine, buf, request.args.get('site', 'BX2'), request.args.get('species', 'Nitric Oxide') )
    myReport.runReport()

    buf.seek(0)

    outfilename = datetime.now().strftime("LonAQN_TestPlot_%Y%m%d_%H%M%S.pdf")

    return send_file(
        buf,
        mimetype='application/pdf',
        as_attachment=False,
        download_name=outfilename
    )

@app.route('/getChart_lonaqn_testplot')
def getChart_lonaqn_testplot():
    buf = io.BytesIO()
   
    myChart = Chart_lonaqn_testplot( engine, buf, request.args.get('site', 'BX2'), request.args.get('species', 'Nitric Oxide') )
    myChart.genChart()

    buf.seek(0)

    outfilename = datetime.now().strftime("LonAQN_TestPlot_%Y%m%d_%H%M%S.png")

    return send_file(
        buf,
        mimetype='image/png',
        as_attachment=False,
        download_name=outfilename
    )


@app.route('/hello')
def hello():
    return "Hello World!"

@app.route('/listsensors')
def listsensors():
    breathe_staging = dbmeta.tables['breathe_staging']
    qry = breathe_staging.select()
    results = dbconn.execute(qry).mappings().all()
    results_dict = [dict(r) for r in results]
    return jsonify(json_list = results_dict)

@app.route('/getlonaqnexclusion', methods = ['GET', 'POST'])
def getlonaqnexclusion():
    lonaqn_excludetb = dbmeta.tables['vw_lonaqn_getexcludelisttb']
    qry = lonaqn_excludetb.select()

    if request.args.get('jtSorting') is not None:
        if request.args.get('jtSorting').endswith('ASC'):
            qry = lonaqn_excludetb.select().order_by( (request.args.get('jtSorting')[:-3]).strip() )
        else:
            qry = lonaqn_excludetb.select().order_by( desc((request.args.get('jtSorting')[:-4]).strip() ) )           

    return runQryGetJSON(qry)

@app.route('/updatelonaqnexclusion', methods = ['GET', 'POST'])
def updatelonaqnexclusion():
    mySiteCode = request.form.get("SiteCode")
    print('update: ' + mySiteCode)
    dbconn.execute(db.text("CALL toggle_exclude_sitecode( :param )"), { "param" : mySiteCode } )
    dbconn.commit()
    return "OK"

@app.route('/breathelistsensorstb', methods = ['GET', 'POST'])
def breathelistsensorstb():
    breathe_staging = dbmeta.tables['breathe_staging']
    qry = breathe_staging.select()
    if request.args.get('jtSorting') is not None:
        if request.args.get('jtSorting').endswith('ASC'):
            qry = breathe_staging.select().order_by( (request.args.get('jtSorting')[:-3]).strip() )
        else:
            qry = breathe_staging.select().order_by( desc((request.args.get('jtSorting')[:-4]).strip() ) )

    return runQryGetJSON(qry)

@app.route('/breathesensordatatb', methods = ['GET', 'POST'])
def breathesensordatatb():
    breathe_staging = dbmeta.tables['breathe_sensordata_staging']
    qry = breathe_staging.select()
    if request.args.get('jtSorting') is not None:
        if request.args.get('jtSorting').endswith('ASC'):
            qry = breathe_staging.select().order_by( (request.args.get('jtSorting')[:-3]).strip() )
        else:
            qry = breathe_staging.select().order_by( desc((request.args.get('jtSorting')[:-4]).strip() ) )

    return runQryGetJSON(qry)

@app.route('/lonaqnlistsensorstb', methods = ['GET', 'POST'])
def lonaqnlistsensorstb():
    lonaqn_staging = dbmeta.tables['lonaqn_staging']
    qry = lonaqn_staging.select()
    if request.args.get('jtSorting') is not None:
        if request.args.get('jtSorting').endswith('ASC'):
            qry = lonaqn_staging.select().order_by( (request.args.get('jtSorting')[:-3]).strip() )
        else:
            qry = lonaqn_staging.select().order_by( desc((request.args.get('jtSorting')[:-4]).strip() ) )

    return runQryGetJSON(qry)

@app.route('/lonaqnsensordatatb', methods = ['GET', 'POST'])
def lonaqnsensordatatb():
    lonaqn_sensordata = dbmeta.tables['vw_lonaqn_sitesensordatatb']
    qry = lonaqn_sensordata.select()
    if request.args.get('jtSorting') is not None:
        if request.args.get('jtSorting').endswith('ASC'):
            qry = lonaqn_sensordata.select().order_by( (request.args.get('jtSorting')[:-3]).strip() )
        else:
            qry = lonaqn_sensordata.select().order_by( desc((request.args.get('jtSorting')[:-4]).strip() ) )

    return runQryGetJSONPaged(qry,lonaqn_sensordata)


if __name__ == '__main__':
    logger.info('Started')
    app.run(host='localhost', port=8080, debug=False, threaded=True)

