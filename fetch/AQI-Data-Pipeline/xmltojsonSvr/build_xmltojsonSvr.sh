#!/bin/sh

echo "INFO: Building the xmltojsonSvr Java class."

javac -classpath /home/user/AQI-Data-Pipeline/venv/lib/python3.13/site-packages/saxon_he/saxon-he-11.4.jar xmltojsonSvr.java

echo "INFO: Done."

