#!/usr/bin/bash

DBSCRIPT="database/getLonAQNAllSiteCodesDailyCMDs.sql"
SHSCRIPT="catch/getLonAQNAllSiteCodesDaily.sh" 

echo "INFO: Building daily LonAQN Fetch Script..."

echo "#!/usr/bin/bash" > ${SHSCRIPT}

mysql -u project -p < ${DBSCRIPT} >> ${SHSCRIPT}

sed -i '/^cmd/d' ${SHSCRIPT}
 
chmod 750 ${SHSCRIPT}

echo "INFO: Done."

