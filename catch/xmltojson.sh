#!/usr/bin/bash

setupVenv() {
  set -uxo pipefail
  python3 -m venv venv
  source venv/bin/activate
}

initVenv() {
  echo "INFO: Initializing Python Virtual Environment..."
  setupVenv

  python3 -m pip install --upgrade mysql-connector-python
  python3 -m pip install --upgrade requests
  python3 -m pip install --upgrade sqlalchemy
  python3 -m pip install --upgrade xmltodict
  python3 -m pip install --upgrade saxonche
  exit 0
}

usage() {
    echo "Usage: $0 [-h|-i] -s SITECODE [-d | -a DD-MM-YYYY -b DD-MM-YYYY]"
  echo "h: Show this message"
  echo "i: Initialize python virtualEnvironment"
  echo "s: Site Code"
  echo "a: Start Date ( DD-MM-YYYY )"
  echo "b: End Date ( DD-MM-YYYY )"
  echo "d: Fetch yesterday's data"

  exit 0
}

SELDAILY=0
SITECODE=""
STARTDATE=""
ENDDATE=""

while getopts hids:a:b: flag
do
  case "${flag}" in
     i)
       initVenv
       ;;
     h)
       usage
       ;;
     d) 
       SELDAILY=1
       ;;
     a)
       STARTDATE=${OPTARG}
       ;;
     b)
       ENDDATE=${OPTARG}
       ;;
     s)
       SITECODE=${OPTARG}
       ;;
     *)
       usage
       ;;
  esac
done

setupVenv

# Launch the App

if [ "${SITECODE}" == "" ] ; then
    echo "ERROR: Sitecode not specified."
    usage
    exit 1
fi

if [ "${SELDAILY}" == "1" ] ; then
    python3 catch/xmltojson.py "${SITECODE}"
else
    if [ "${STARTDATE}" == "" ] ; then
        echo "ERROR: Start date not specified."
        usage
        exit 1
    fi

    if [ "${ENDDATE}" == "" ] ; then
        echo "ERROR: End date not specified."
        usage
        exit 1
    fi

    python3 catch/xmltojson.py "${SITECODE}" "${STARTDATE}" "${ENDDATE}"
fi
