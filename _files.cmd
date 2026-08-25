@echo off
REM Read-only HTTP file server for Zotero PDF storage (B pulls full papers)
title zotero PDF file service (28080)
echo ============================================
echo  serving Zotero storage folder (read-only) on
echo  http://127.0.0.1:28080  (tunneled to B as localhost:28080)
echo  keep this window OPEN while in use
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
if "%ZOTERO_DATA_DIR%"=="" (
    echo [ERROR] ZOTERO_DATA_DIR missing in config.env
    pause
    exit /b 1
)

cd /d "%ZOTERO_DATA_DIR%"
python -m http.server 28080 --bind 127.0.0.1 --directory "%ZOTERO_DATA_DIR%\storage"
echo.
echo File service stopped.
pause
