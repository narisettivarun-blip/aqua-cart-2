@echo off
REM Double-click to run Aqua Cart on Windows
cd /d "%~dp0"
where py >nul 2>nul && (py -3 run.py) || (python run.py)
if errorlevel 1 echo. & echo Could not start. Install Python 3.12 from python.org and tick "Add to PATH".
pause
