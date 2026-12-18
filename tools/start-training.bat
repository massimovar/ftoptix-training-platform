@echo off
title FT Optix Training
echo.
echo   Starting FT Optix Training environment...
echo.
cd /d "%~dp0..\quiz" || exit /b 1
start "" "%~dp0..\course\website\index.html"
start "" http://localhost:8000
node server\server.js
