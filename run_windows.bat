@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b 1)
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv || (pause & exit /b 1)
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install -r requirements.txt || (pause & exit /b 1)
) else (
  call .venv\Scripts\activate.bat
)
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  rem Streamlit otherwise stops at an "Email:" prompt on its very first run
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  (echo [general]& echo email = "") > "%USERPROFILE%\.streamlit\credentials.toml"
)
python -m core.secure cert workspace\tls >nul || (pause & exit /b 1)
echo Your browser may warn about a self-signed certificate: click Advanced, then Continue to localhost. The connection is encrypted.
streamlit run app.py --server.sslCertFile workspace\tls\localhost.crt --server.sslKeyFile workspace\tls\localhost.key
pause
