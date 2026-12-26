CREATE USER projectssl@'server1' REQUIRE X509;
GRANT ALL PRIVILEGES ON airquality.* TO projectssl@'server1';
CREATE USER projectssl@'server3' REQUIRE X509;
GRANT ALL PRIVILEGES ON airquality.* TO projectssl@'server3';
CREATE USER projectssl@'server4' REQUIRE X509;
GRANT ALL PRIVILEGES ON airquality.* TO projectssl@'server4';
CREATE USER mysqlbackup@'server3' REQUIRE X509;
GRANT ALL ON *.* TO mysqlbackup@'server3';
GRANT CREATE, INSERT, DROP, UPDATE ON mysql.backup_progress TO mysqlbackup@'server3';
GRANT CREATE, INSERT, DROP, UPDATE, SELECT, ALTER ON mysql.backup_history TO mysqlbackup@'server3';

