@echo off
chcp 65001 >nul
title Atelier Patines
cd /d "%~dp0"

if not exist server.py (
    if not exist Patines\server.py (
        echo Premiere utilisation : recuperation de l application depuis GitHub...
        git clone https://github.com/Phil29360/Patines.git
        if errorlevel 1 (
            echo.
            echo ERREUR : Git n est pas installe ou le depot est inaccessible.
            echo Installez Git depuis https://git-scm.com/download/win puis reessayez,
            echo ou telechargez le ZIP depuis https://github.com/Phil29360/Patines
            pause
            exit /b 1
        )
    )
    cd Patines
)

set "URL=http://127.0.0.1:8080"

rem Detection du navigateur reellement installe (Firefox d'abord, puis Chrome, puis Edge)
set "BROWSER="
if exist "%ProgramFiles%\Mozilla Firefox\firefox.exe" set "BROWSER=%ProgramFiles%\Mozilla Firefox\firefox.exe"
if not defined BROWSER if exist "%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe" set "BROWSER=%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe"
if not defined BROWSER if exist "%LOCALAPPDATA%\Mozilla Firefox\firefox.exe" set "BROWSER=%LOCALAPPDATA%\Mozilla Firefox\firefox.exe"
if not defined BROWSER if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "BROWSER=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined BROWSER if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "BROWSER=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined BROWSER if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "BROWSER=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not defined BROWSER if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "BROWSER=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"

rem Petit script temporise qui ouvre le navigateur 2 secondes apres le demarrage du serveur
set "OPENER=%TEMP%\ouvrir-patines.bat"
if defined BROWSER (
    (echo @echo off
    echo timeout /t 2 ^>nul
    echo start "" "%BROWSER%" "%URL%")>"%OPENER%"
) else (
    (echo @echo off
    echo timeout /t 2 ^>nul
    echo start "" "%URL%")>"%OPENER%"
)
start "" /min "%OPENER%"

echo.
echo  ============================================
echo   Atelier Patines
echo   Le serveur demarre sur %URL%
echo   Fermez cette fenetre pour arreter l application.
echo  ============================================
echo.

python server.py
if errorlevel 1 (
    py server.py
    if errorlevel 1 (
        echo.
        echo ERREUR : Python n a pas ete trouve.
        echo Installez Python depuis https://www.python.org/downloads/
        echo en cochant la case "Add Python to PATH" pendant l installation.
        pause
        exit /b 1
    )
)
del "%OPENER%" 2>nul
pause
