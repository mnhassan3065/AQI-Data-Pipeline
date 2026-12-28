#!/bin/sh

INPUT_FIFO=/tmp/cmdin
OUTPUT_FIFO=/tmp/cmdout

if [ -e ${INPUT_FIFO} ] ; then
    rm ${INPUT_FIFO}
fi

mkfifo ${INPUT_FIFO}

if [ -e ${OUTPUT_FIFO} ] ; then
    rm ${OUTPUT_FIFO}
fi

mkfifo ${OUTPUT_FIFO}

 java -ea -cp .:/home/user/AQI-Data-Pipeline/venv/lib/python3.13/site-packages/saxon_he/saxon-he-11.4.jar xmltojsonSvr
