@echo off
title NQ100 CFD Intelligence v3 — Instalator
color 0A
echo.
echo  =====================================================
echo   NQ100 CFD Intelligence Dashboard  v3
echo   + Auto-Updater  + Wykres  + Dzwiek  + XTB
echo  =====================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  [BLAD] Python nie jest zainstalowany!
    echo  Pobierz z: https://www.python.org/downloads/
    echo  Zaznacz "Add Python to PATH" podczas instalacji.
    pause & exit /b 1
)

echo  [OK] Python znaleziony.
echo  Instalowanie bibliotek...
echo.

pip install yfinance pandas numpy websocket-client matplotlib --upgrade --quiet

if errorlevel 1 (
    echo  [BLAD] Instalacja bibliotek nie powiodla sie.
    pause & exit /b 1
)

echo  [OK] Wszystkie biblioteki zainstalowane.
echo  Uruchamianie aplikacji...
echo.

cd /d "%~dp0"
python main.py

if errorlevel 1 (
    echo  [BLAD] Aplikacja zakonczyla sie bledem.
    pause
)
