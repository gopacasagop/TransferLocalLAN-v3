@echo off
title Transfer Local LAN
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
python main.py
pause
