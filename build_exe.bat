@echo off
setlocal enabledelayedexpansion

echo ============================================
echo Building Neo Cutter
echo Desenvolvido por Neandro Avelino
echo LinkedIn: https://www.linkedin.com/in/neandro-avelino/
echo ============================================

python -m pip install --upgrade pyinstaller
python -m pip install -r requirements.txt

set ADDDATA=
if exist floating.png set ADDDATA=!ADDDATA! --add-data "floating.png;."
if exist pngquant.exe set ADDDATA=!ADDDATA! --add-data "pngquant.exe;."
if exist LICENSE.txt set ADDDATA=!ADDDATA! --add-data "LICENSE.txt;."
if exist README.txt set ADDDATA=!ADDDATA! --add-data "README.txt;."

set ICONCMD=
if exist icon.ico set ICONCMD=--icon=icon.ico

pyinstaller --clean --onefile --windowed !ICONCMD! !ADDDATA! --name "Neo Cutter" neo_cutter.py

echo.
echo Build concluido.
echo EXE em: dist\Neo Cutter.exe
echo.
echo Para instalar/atualizar sobrescrevendo a versao anterior, rode:
echo install_or_update.bat
echo.
pause
