@echo off
setlocal

set "BASE_DIR=%~dp0"
set "PROCDUMP=%BASE_DIR%procdump.exe"
set "DUMP_DIR=%BASE_DIR%CrashDumps"
set "TARGET_PID=%~1"

if not exist "%PROCDUMP%" (
    exit /b 1
)

if not exist "%DUMP_DIR%" mkdir "%DUMP_DIR%"

set "STAMP=%DATE:/=-%_%TIME::=-%"
set "STAMP=%STAMP: =0%"
set "STAMP=%STAMP:.=-%"
set "LOG_FILE=%DUMP_DIR%\procdump_%STAMP%.log"

if "%TARGET_PID%"=="" (
    "%PROCDUMP%" -accepteula -e -ma -w THMHJ.exe "%DUMP_DIR%" > "%LOG_FILE%" 2>&1
) else (
    "%PROCDUMP%" -accepteula -e -ma %TARGET_PID% "%DUMP_DIR%" > "%LOG_FILE%" 2>&1
)
