#!/usr/bin/bash

echo "Command name: $0"

if [ "`basename $0`" == "doFetch.sh" ] ; then
    echo "ERROR: This script cannot be launched directly."
    exit 1
fi

OLDPWD=`pwd`
export TGTSCRIPTPATH="fetch"

if [ ! -d ${TGTSCRIPTPATH} ] ; then
    echo "ERROR: Path not found: ${TGTSCRIPTPATH}"
    exit 1
fi

cd ${TGTSCRIPTPATH}

TGTSCRIPTFILE="`basename $0`.sh"
TGTSCRIPTFILE="${TGTSCRIPTFILE//doFetch_/}"

if [ ! -f ${TGTSCRIPTFILE} ] ; then
     echo "ERROR: Command script not found: ${TGTSCRIPTFILE}"
     exit 1
fi

TGTCMD="./${TGTSCRIPTFILE}"

echo "INFO: Running: ${TGTCMD}..."

./${TGTCMD}

cd ${OLDPWD}

