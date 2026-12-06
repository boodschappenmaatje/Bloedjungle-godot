@echo off
rem Windows: dubbelklik, of sleep een Meshy .zip/.glb op dit bestand. Draait de importstraat zonder AI.
cd /d "%~dp0\..\.."
python tools\importstraat\start.py %*
echo.
pause
