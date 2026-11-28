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

echo.
echo  ============================================
echo   Atelier Patines
echo   Le serveur va demarrer sur http://127.0.0.1:8080
echo   Fermez cette fenetre pour arreter l application.
echo  ============================================
echo.

rem Ouvre le navigateur : essaie Chrome, Firefox, puis Edge (toujours present sur Windows)
start "" cmd /c "timeout /t 2 >nul & (start chrome http://127.0.0.1:8080 2>nul || start firefox http://127.0.0.1:8080 2>nul || start msedge http://127.0.0.1:8080)"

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
pause
