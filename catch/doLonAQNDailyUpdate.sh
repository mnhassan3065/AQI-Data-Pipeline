#!/usr/bin/bash

./catch/getLonAQNAllSiteCodesDailyCMDs.sh

./catch/getLonAQNAllSiteCodesDaily.sh

mysql airquality < database/species.sql

./database/backup.sh
