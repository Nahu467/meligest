@echo off
set BACKUP_FOLDER=C:\backups_meli
set DB_NAME=meli_ordenes
set MYSQL_USER=root
set MYSQL_PASS=

if not exist "%BACKUP_FOLDER%" (
  mkdir "%BACKUP_FOLDER%"
)

set FILENAME=%BACKUP_FOLDER%\%DB_NAME%_backup_%DATE:~10,4%-%DATE:~7,2%-%DATE:~4,2%_%TIME:~0,2%-%TIME:~3,2%-%TIME:~6,2%.sql
echo Backing up database to %FILENAME%
mysqldump -u %MYSQL_USER% --password=%MYSQL_PASS% %DB_NAME% > "%FILENAME%"
echo Done.
