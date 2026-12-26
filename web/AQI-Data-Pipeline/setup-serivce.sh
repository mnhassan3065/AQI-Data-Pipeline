#!/usr/bin/bash

if [ "${EUID}" -ne 0 ] ; then
    echo "ERROR: This script must be run as root."
    exit 1
fi

MYSYSTEMDSCRIPT=AQIDataPipelineWeb.service

SYSTEMDTGTPATH=/etc/systemd/system/

echo "INFO: Setting up systemd script: ${MYSYSTEMDSCRIPT}"

cp ${MYSYSTEMDSCRIPT} ${SYSTEMDTGTPATH}

systemctl daemon-reload
systemctl enable ${MYSYSTEMDSCRIPT}
systemctl start ${MYSYSTEMDSCRIPT}

