@echo off
REM zotero-mcp local service on port 23001 (search + attachment paths)
title zotero-mcp service (23001)
echo ============================================
echo  zotero-mcp service 23001 (search + attachment path)
echo  keep this window OPEN while in use
echo  close it (or reboot) to stop
echo ============================================
echo.
REM ---- load config from config.env (copy config.env.example -> config.env) ----
if not exist "%~dp0config.env" (
    echo [ERROR] config.env not found next to this script.
    echo         Copy config.env.example to config.env and fill in your values.
    pause
    exit /b 1
)
for /f "usebackq eol=# tokens=1,* delims==" %%a in ("%~dp0config.env") do set "%%a=%%b"
if "%ZOTERO_DB_PATH%"=="" (
    echo [ERROR] ZOTERO_DB_PATH missing in config.env
    pause
    exit /b 1
)

set PYTHONIOENCODING=utf-8
set ZOTERO_LOCAL=true
set ZOTERO_SEARCH_BACKEND=sqlite
cd /d %USERPROFILE%
"%USERPROFILE%\.local\bin\zotero-mcp.exe" serve --transport streamable-http --host 127.0.0.1 --port 23001
echo.
echo Service stopped.
pause
