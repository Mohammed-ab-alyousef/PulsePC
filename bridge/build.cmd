@echo off
cd /d "%~dp0"
if not exist vendor\LibreHardwareMonitorLib.dll (
    echo Extract the official LibreHardwareMonitor 0.9.6 Windows archive into bridge\vendor first.
    exit /b 1
)
set "PULSE_CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%PULSE_CSC%" set "PULSE_CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
"%PULSE_CSC%" /nologo /target:exe /platform:x64 /reference:System.Web.Extensions.dll /out:vendor\SensorBridge.exe SensorBridge.cs
if errorlevel 1 exit /b 1
copy /y vendor\LibreHardwareMonitor.exe.config vendor\SensorBridge.exe.config >nul
echo Sensor bridge built.
