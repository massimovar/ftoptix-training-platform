@echo off
title FT Optix Training Quiz Server
echo.
echo   Starting FT Optix Training Quiz Server...
echo.
cd /d "%~dp0" || exit /b 1
where node >nul 2>nul
if errorlevel 1 (
	echo Node.js was not found on PATH. Install Node.js before starting the quiz.
	exit /b 1
)
if not exist "server\server.js" (
	echo server\server.js was not found beside this launcher. Restore the complete quiz folder.
	exit /b 1
)
echo   Open the local URL printed below after the server is ready.
node server\server.js
exit /b %errorlevel%
