#!/usr/bin/python3

import sys
import logging
import configparser
import urllib3
import xmltodict, json
import pprint
import sqlalchemy as db
from sqlalchemy.dialects.mysql import insert as mysql_insert
from saxonche import *
from datetime import date, timedelta, datetime

def fixkey(key):
   return key.replace("@", "")

def normalize(data):
    if isinstance(data, dict):
        data = { fixkey(key): normalize(value) for key, value in data.items() }
    elif isinstance(data, list):
        data = [ normalize(item) for item in data ]

    return data

logger = logging.getLogger(__name__)

logging.basicConfig(filename='log/lonaqn.log', level=logging.INFO)
logger.info('Started')

if len(sys.argv) < 2: 
    logging.error("Sitecode missing.") 
    print("ERROR: Sitecode missing.")
    sys.exit(1)

sitecode = sys.argv[1]

if len(sys.argv) < 4:
    startdate = (date.today() - timedelta(days = 1)).strftime('%d-%m-%Y')
    enddate = (date.today()).strftime('%d-%m-%Y')
else:
    startdate = sys.argv[2]
    enddate = sys.argv[3]

Config = configparser.ConfigParser()

logging.info('Reading config file...')
Config.read("project.ini")

urlroot = Config.get('LonAQN', 'URLROOT')

urldatawidexml = 'Data/Wide/Site/SiteCode=' + sitecode + '/StartDate=' + startdate + '/EndDate=' + enddate

urlfetch = urlroot + urldatawidexml

xmltxt = ((urllib3.request("GET", urlfetch)).data).decode("utf-8")

proc = PySaxonProcessor(license=False)

#with open('sensorsdata.lonaqn.raw.xml') as fdxml:
#  xmltxt = fdxml.read()

xsltproc = proc.new_xslt30_processor()
srcxmldoc = proc.parse_xml( xml_text = xmltxt )
executable = xsltproc.compile_stylesheet(stylesheet_file="catch/lonaqn-transform.xslt")
outxmldoc = executable.transform_to_string(xdm_node=srcxmldoc)

#with open('lonaqn-test.xml') as fd:
#    o = xmltodict.parse(fd.read())

o = xmltodict.parse( outxmldoc )

mysqldbconnstring = Config.get('MYSQLDB', 'CONNSTR')

logging.info("Attempting to connect to db...")

engine = db.create_engine(mysqldbconnstring, echo=True)

dbconn = engine.connect()
dbmeta = db.MetaData()

data = normalize(o)

logging.info('Creating staging table...')

# Example to create a simple test table
StagingTable = db.Table('lonaqn_sensordata_staging', dbmeta,
    db.Column('Species', db.String(255)),
    db.Column('Unit', db.String(255)),
    db.Column('SiteCode', db.String(255)),
    db.Column('MeasurementDateGMT', db.DateTime),
    db.Column('Data', db.Float)
)
dbmeta.create_all(engine)

logging.info("Loading data to staging table...")

for measurements in data['AirQualityData']['RawAQData']['Data']:
    print ( measurements )

    try:
        mymeasurementdategmt = datetime.strptime(measurements['MeasurementDateGMT'],'%Y-%m-%d %H:%M')
    except:
        mymeasurementdategmt = None

    i = 1

    try:
        while True:    
            stmt = mysql_insert(StagingTable).values( SiteCode = sitecode,
                MeasurementDateGMT = mymeasurementdategmt,
                Species = measurements['Data' + str(i) + 'Species'],
                Unit = measurements['Data' + str(i) + 'Unit'],
                Data = measurements['Data' + str(i)] if measurements['Data' + str(i)] else None
            )
            stmt = stmt.on_duplicate_key_update({c.name: stmt.inserted[c.name] for c in StagingTable.columns})
            
            res = dbconn.execute(stmt)
            
            i = i + 1
    except KeyError:
        
         i = 1

#print(data)

#pp = pprint.PrettyPrinter(indent=4)
#pp.pprint(json.dumps(data))

dbconn.commit()

logging.info('Done.')
