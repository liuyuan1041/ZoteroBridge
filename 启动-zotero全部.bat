@echo off
REM One-click start of ALL zotero services for A->B access.
REM Opens 3 windows: zotero-mcp service + PDF file service + reverse tunnel.
title zotero all-in-one launcher
echo ============================================
echo  Starting all zotero services on A ...
echo   1) zotero-mcp service   (127.0.0.1:23001)
echo   2) PDF file service     (127.0.0.1:28080)
echo   3) reverse tunnel to B  (B:23000/28080)
echo  Keep all 3 opened windows OPEN while in use.
echo ============================================
echo.

REM 1) zotero-mcp service (search + attachment paths) - real multiline .cmd (sets env reliably)
start "" "%~dp0_service.cmd"

REM 2) PDF file service (expose storage so B can pull full papers)
start "" "%~dp0_files.cmd"

REM 3) reverse tunnel to B (MCP 23000 + files 28080) -- launch a real multiline .cmd
start "" "%~dp0_tunnel.cmd"

echo.
echo All 3 windows launched. Keep them OPEN. Closing any = that service stops.
pause
