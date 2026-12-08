delete from lonaqn_sensordata_staging where sitecode in ( select sitecode from lonaqn_excluded_sitecodes ) ;


