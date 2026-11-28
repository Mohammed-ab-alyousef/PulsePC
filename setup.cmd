@echo off
cd /d "%~dp0"
python -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Ready. Run start.cmd
pause
exit /b 0
:failed
echo Setup failed. Install Python with Add python.exe to PATH enabled, then retry.
pause
exit /b 1
