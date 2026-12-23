@echo off
title Build Windows EXE - Transfer Local LAN
echo [1/3] Instalare dependente si PyInstaller...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller

echo.
echo [2/3] Compilare executabil (.exe)...
python -m PyInstaller --noconfirm --onefile --windowed ^
  --name "TransferLocalLAN" ^
  main.py

echo.
echo [3/3] Gata! Executabilul este in: dist\TransferLocalLAN.exe
pause
