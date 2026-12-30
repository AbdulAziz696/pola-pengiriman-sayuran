@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -c "import streamlit, altair, sklearn, pandas, numpy, threadpoolctl; assert hasattr(streamlit,'grid')" >nul 2>&1
if errorlevel 1 (
    echo Python atau paket yang diperlukan belum tersedia.
    echo Ikuti bagian Instalasi di README.md dari folder hasil ekstraksi.
    pause
    exit /b 1
)
echo Membuka Pola Pengiriman Sayuran. Tekan Ctrl+C untuk berhenti.
"%PYTHON%" -m streamlit run streamlit_app.py --server.address=127.0.0.1 --browser.serverAddress=127.0.0.1 --server.headless=false --browser.gatherUsageStats=false
if errorlevel 1 pause
endlocal
