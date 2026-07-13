@echo off
REM Yozgi Maktab Toʻlov Nazorati -- bitta .exe faylga paketlash
pyinstaller --onefile --name YozgiMaktab ^
  --add-data "app/templates;templates" ^
  --add-data "app/static;static" ^
  --add-data "app/data;data" ^
  run_app.py

echo.
echo Tayyor: dist\YozgiMaktab.exe
