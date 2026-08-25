@echo off
REM A->B reverse tunnels: B:23000->A:23001 (zotero-mcp) + B:28080->A:28080 (IDF files)
title zotero reverse tunnel (B:23000->23001, B:28080->28080)
echo ============================================
echo  A -> B reverse SSH tunnels
echo  B localhost:23000 -> A localhost:23001 (zotero MCP)
echo  B localhost:28080 -> A localhost:28080 (PDF file service)
echo  keep this window OPEN while in use
echo  auto-reconnects on drop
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
if "%B_SSH_TARGET%"=="" (
    echo [ERROR] B_SSH_TARGET missing in config.env
    pause
    exit /b 1
)

:loop
echo [%date% %time%] connecting to B (%B_SSH_TARGET%)...
"%WINDIR%\System32\OpenSSH\ssh.exe" -o ConnectTimeout=8 -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -N -R 23000:127.0.0.1:23001 -R 28080:127.0.0.1:28080 %B_SSH_TARGET%
echo Tunnel dropped/closed. Retrying in 5s ... (Ctrl+C to exit)
ping -n 6 127.0.0.1 >nul
goto loop
