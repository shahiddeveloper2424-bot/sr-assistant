@echo off
title SR Assistant v4
cd /d "%~dp0"
echo SR Assistant v4 start ho raha hai...
echo Browser me ye kholo: http://localhost:8765
start "" http://localhost:8765
python app.py
if errorlevel 1 (
  echo.
  echo Python nahi mila. python.org se Python install karo,
  echo install karte waqt "Add Python to PATH" par tick lazmi lagana.
  pause
)
