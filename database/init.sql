
-- Fresh-install schema bootstrap. Run once from the repository root:
--   mysql airquality < database/init.sql
--
-- The loaders then populate the staging tables. After the first load run:
--   mysql airquality < database/post_load.sql
--
-- constraints.sql checks information_schema before adding each foreign key,
-- so the bootstrap is safe to re-run.

SOURCE database/tables.sql;
SOURCE database/procs.sql;
SOURCE database/constraints.sql;
SOURCE database/species.sql;
SOURCE database/localauthority.sql;
SOURCE database/views.sql;
SOURCE database/views_capture.sql;
SOURCE database/views_summary.sql;
