@echo off
setlocal

set APP_NAME=Neo Cutter
set INSTALL_DIR=%LOCALAPPDATA%\NeoCutter
set EXE_SOURCE=dist\Neo Cutter.exe
set EXE_TARGET=%INSTALL_DIR%\Neo Cutter.exe
set LICENSE_FILE=LICENSE.txt

if not exist "%EXE_SOURCE%" (
    echo ERRO: "%EXE_SOURCE%" nao encontrado.
    echo Rode build_exe.bat antes.
    pause
    exit /b 1
)

echo ============================================
echo %APP_NAME% - Instalacao / Atualizacao
echo Desenvolvida por Neandro Avelino
echo LinkedIn: https://www.linkedin.com/in/neandro-avelino/
echo ============================================
echo.

if exist "%LICENSE_FILE%" (
    type "%LICENSE_FILE%"
    echo.
)

echo.
echo Esta instalacao vai copiar/sobrescrever:
echo "%EXE_TARGET%"
echo.

set /p ACCEPT=Voce aceita os termos acima e deseja instalar/atualizar? (S/N): 

if /I not "%ACCEPT%"=="S" (
    echo Instalacao cancelada.
    pause
    exit /b 0
)

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

copy /Y "%EXE_SOURCE%" "%EXE_TARGET%" >nul

if errorlevel 1 (
    echo ERRO ao copiar o executavel.
    pause
    exit /b 1
)

echo.
echo Instalacao/atualizacao concluida com sucesso.
echo Local:
echo "%EXE_TARGET%"
echo.

set /p RUNNOW=Deseja abrir o Neo Cutter agora? (S/N): 
if /I "%RUNNOW%"=="S" start "" "%EXE_TARGET%"

pause
