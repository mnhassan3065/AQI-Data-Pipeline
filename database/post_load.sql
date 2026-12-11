
-- Data-dependent refresh. Run after the first load, and after each daily
-- LAQN update (or use catch/doLonAQNDailyUpdate.sh, which runs these files).
-- Safe to re-run.

SOURCE database/species.sql;
SOURCE database/localauthority.sql;
SOURCE database/union_networks.sql;
SOURCE database/views.sql;
SOURCE database/views_capture.sql;
SOURCE database/views_summary.sql;
