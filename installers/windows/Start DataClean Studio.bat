@echo off
setlocal
cd /d "%~dp0"
title DataClean Studio
rem Everything (Python, packages, cache) stays inside this folder, so removing the folder removes it all.
set "UV=%~dp0bin\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%~dp0.python"
set "UV_CACHE_DIR=%~dp0.uv-cache"
set "UV_PYTHON_PREFERENCE=only-managed"

if not exist ".venv\Scripts\python.exe" (
  echo First run: downloading Python and setting up DataClean Studio. This takes a few minutes and needs internet.
  "%UV%" venv --python 3.12 .venv || goto :fail
)
fc /b requirements.txt .venv\.deps-ok >nul 2>&1
if errorlevel 1 (
  echo Installing packages...
  "%UV%" pip install --python .venv\Scripts\python.exe -r requirements.txt || goto :fail
  copy /y requirements.txt .venv\.deps-ok >nul
)
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  rem Streamlit otherwise stops at an "Email:" prompt on its very first run
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  (echo [general]& echo email = "") > "%USERPROFILE%\.streamlit\credentials.toml"
)
".venv\Scripts\python.exe" -m core.secure cert workspace\tls >nul || goto :fail
echo Your browser may warn about a self-signed certificate: click Advanced, then Continue to localhost. The connection is encrypted.
echo Starting DataClean Studio. Your browser will open. Keep this window open while you use the app.
".venv\Scripts\python.exe" -m streamlit run app.py --server.sslCertFile workspace\tls\localhost.crt --server.sslKeyFile workspace\tls\localhost.key
goto :eof

:fail
echo.
echo Setup failed. Check your internet connection and run this again.
pause
exit /b 1
