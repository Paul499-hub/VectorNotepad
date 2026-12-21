@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "venote_image_args=--no-build --pull never"
docker compose config --environment | findstr /x /c:"HF_HUB_OFFLINE=0" >nul
if not errorlevel 1 set "venote_image_args=--pull missing"

docker compose up -d %venote_image_args%
if errorlevel 1 (
    echo Could not start VeNote GPU. For initial setup, set HF_HUB_OFFLINE=0 in .env and run this again.
    pause
    exit /b 1
)

echo Waiting for Venote...
for /l %%i in (1,1,120) do (
    curl.exe --silent --fail --max-time 2 --output NUL http://127.0.0.1:48721/
    if not errorlevel 1 goto ready
    timeout /t 2 /nobreak >nul
)

echo Venote did not become ready. Check docker compose logs backend.
pause
exit /b 1

:ready
docker compose exec backend python3 -m app.unlock_client
if errorlevel 1 exit /b 1

start "" "http://127.0.0.1:48721/ui/home"
