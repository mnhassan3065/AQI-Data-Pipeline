#!/usr/bin/bash

#set -euo pipefail

echo "INFO: Setting up command alias softlinks..."

ln -s ./doFetch.sh ./doFetch_breathe
ln -s ./doFetch.sh ./doFetch_breathe_sensordata

ln -s ./doFetch.sh ./doFetch_getLonAQNAllSiteCodesDaily
ln -s ./doFetch.sh ./doFetch_getLonAQNAllSiteCodesDailyCMDs
ln -s ./doFetch.sh ./doFetch_mgmt
ln -s ./doFetch.sh ./doFetch_lonaqn
ln -s ./doFetch.sh ./doLonAQNDailyUpdate

echo "INFO: Installing / initialising Python virtual environment..."
# Ubuntu
sudo apt-get install -y python3.14-venv python3-tk
python3 -m venv ./venv

. ./wrapper.common

PROJECT_ROOT=.
checkOpts "-i"

echo "INFO: Installing the crontab..."

cat ./crontab.txt | envsubst '$PWD' > crontab.cron

crontab ./crontab.cron

echo "INFO: Done."

