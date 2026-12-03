#!/usr/bin/python3

import logging
import configparser
import json
import requests

import sqlalchemy as db
from datetime import datetime

def fixkey(key):
    return key.replace("@", "")

def normalize(data):
    if isinstance(data, dict):
        return {fixkey(key): normalize(value) for key, value in data.items()}
    elif isinstance(data, list):
        data = [normalize(item) for item in data]
    return data

logger = logging.getLogger(__name__)

logging.basicConfig(filename='log/breathe.log', level=logging.INFO)
logger.info('Started')

Config = configparser.ConfigParser()
Config.read("project.ini")

urlroot = Config.get("LonAQN", "URLROOT")
defgroupname = Config.get("LonAQN", "DEFGROUPNAME")
defformat = Config.get("LonAQN", "DEFFORMAT")

mysqldbconnsting = Config.get("MYSQLDB", "CONNSTR")

logging.info("DB connstring: " + mysqldbconnsting)
logging.info("Attempting to connect to DB...")

engine = db.create_engine(mysqldbconnsting, echo=True)

dbconn = engine.connect()
dbmetadata = db.MetaData()

logging.info("Setting up requests session.")
session = requests.Session()

rq_listsensors = 'Information/MonitoringSites/GroupName=' + defgroupname + '/' + defformat

logging.info('Fetching data : ListSensors')
response = session.get(urlroot + rq_listsensors)

response.raise_for_status()

logging.info('Printing SiteCode')
data = response.json()
data = normalize(data)

logging.info('Creating staging table...')

StagingTable = db.Table('lonaqn_staging', dbmetadata,
    db.Column('LocalAuthorityCode', db.Integer),
    db.Column('LocalAuthorityName', db.String(255)),
    db.Column('SiteCode', db.String(255)),
    db.Column('SiteName', db.String(255)),
    db.Column('SiteType', db.String(255)),
    db.Column('DateClosed', db.DateTime),
    db.Column('DateOpened', db.DateTime),
    db.Column('Latitude', db.Float),
    db.Column('Longitude', db.Float),
    db.Column('LatitudeWGS84', db.Float),
    db.Column('LongitudeWGS84', db.Float),
    db.Column('DisplayOffsetX', db.Float),
    db.Column('DisplayOffsetY', db.Float),
    db.Column('DataOwner', db.String(255)),
    db.Column('DataManager', db.String(255)),
    db.Column('SiteLink', db.String(255))
    )
dbmetadata.create_all(engine)

logging.info('Inserting data into staging table...')

for sensor in data['Sites']['Site']:
    logging.info("Adding data for : " + sensor['SiteCode'])

    try:
        mydateopened = datetime.strptime(sensor['DateOpened'], '%Y-%m-%d %H:%M:%S')
    except:
        mydateopened = None

    try:
        mydateclosed = datetime.strptime(sensor['DateClosed'], '%Y-%m-%d %H:%M:%S')
    except:
        mydateclosed = None
    
        #!/usr/bin/python3

import logging
import configparser
import json
import requests

import sqlalchemy as db
from datetime import datetime

def fixkey(key):
   return key.replace("@", "")

def normalize(data):
    if isinstance(data, dict):
        data = { fixkey(key): normalize(value) for key, value in data.items() }
    elif isinstance(data, list):
        data = [ normalize(item) for item in data ]

    return data
 
logger = logging.getLogger(__name__)

logging.basicConfig(filename='log/breathe.log', level=logging.INFO)
logger.info('Started')

Config = configparser.ConfigParser()

logging.info('Reading config file...')
Config.read("project.ini")

urlroot = Config.get('LonAQN', 'URLROOT')
defgroupname = Config.get('LonAQN', 'DEFGROUPNAME')
defformat = Config.get('LonAQN', 'DEFFORMAT')

mysqldbconnstring = Config.get('MYSQLDB', 'CONNSTR')

logging.info("DB Connstring: " + mysqldbconnstring) 
logging.info("Attempting to connect to db...")

engine = db.create_engine(mysqldbconnstring, echo=True)

dbconn = engine.connect()
dbmeta = db.MetaData()

logging.info('Setting up request session.')
session = requests.Session()

rq_listsensors = 'Information/MonitoringSites/GroupName=' + defgroupname + '/' + defformat

logging.info('Fetching data : ListSensors')
response = session.get(urlroot + rq_listsensors)

response.raise_for_status()

#print ( response.content )

logging.info('Printing SiteCode')
data = response.json()
data = normalize(data)
#data = json.loads(data)

#print ( json.dumps( data , indent = 2 ) )

logging.info('Creating staging table...')

# Example to create a simple test table
StagingTable = db.Table('lonaqn_staging', dbmeta,
    db.Column('LocalAuthorityCode', db.Integer),
    db.Column('LocalAuthorityName', db.String(255)),
    db.Column('SiteCode', db.String(255)),
    db.Column('SiteName', db.String(255)),
    db.Column('SiteType', db.String(255)),
    db.Column('DateClosed', db.DateTime),
    db.Column('DateOpened', db.DateTime),
    db.Column('Latitude', db.Float),
    db.Column('Longitude', db.Float),
    db.Column('LatitudeWGS84', db.Float),
    db.Column('LongitudeWGS84', db.Float),
    db.Column('DisplayOffsetX', db.Float),
    db.Column('DisplayOffsetY', db.Float),
    db.Column('DataOwner', db.String(255)),
    db.Column('DataManager', db.String(255)),
    db.Column('SiteLink', db.String(255))
    )
dbmeta.create_all(engine)

logging.info("Loading data to staging table...")

#print ( data ) 

for sensor in data['Sites']['Site']:
    logging.info("Adding data for: " + sensor['SiteCode'])
#    print("SiteCode: " + sensor['SiteCode'])

    try:
        mydateopened = datetime.strptime(sensor['DateOpened'],'%Y-%m-%d %H:%M:%S')
    except:
        mydateopened = None

    try:
        mydateclosed = datetime.strptime(sensor['DateClosed'],'%Y-%m-%d %H:%M:%S')
    except:
        mydateclosed = None

    stmt = db.insert(StagingTable).values( LocalAuthorityCode = sensor['LocalAuthorityCode'],
    LocalAuthorityName = sensor['LocalAuthorityName'],
    SiteCode = sensor['SiteCode'],
    SiteName = sensor['SiteName'],
    SiteType = sensor['SiteType'],
    DateClosed = mydateclosed,
    DateOpened = mydateopened,
    Latitude = sensor['Latitude'] if sensor['Latitude'] else None,
    Longitude = sensor['Longitude'] if sensor['Longitude'] else None,
    LatitudeWGS84 = sensor['LatitudeWGS84'] if sensor['LatitudeWGS84'] else None,
    LongitudeWGS84 = sensor['LongitudeWGS84'] if sensor['LongitudeWGS84'] else None,
    DisplayOffsetX = sensor['DisplayOffsetX'] if sensor['DisplayOffsetX'] else None,
    DisplayOffsetY = sensor['DisplayOffsetY'] if sensor['DisplayOffsetY'] else None,
    DataOwner = sensor['DataOwner'],
    DataManager = sensor['DataManager'],
    SiteLink = sensor['SiteLink']
    )

    res = dbconn.execute(stmt) 
    dbconn.commit()

logging.info('Done.')
