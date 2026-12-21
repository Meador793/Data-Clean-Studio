@echo off
setlocal
cd /d "%~dp0"
set "UV=%~dp0bin\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%~dp0.python"
set "UV_CACHE_DIR=%~dp0.uv-cache"
if not exist ".venv\Scripts\python.exe" (
  echo Start DataClean Studio once first, then run this.
  pause
  exit /b 1
)
echo Installing database drivers listed in requirements-db.txt (edit it to skip ones you don't need)...
echo SQL Server also needs "ODBC Driver 18 for SQL Server" from Microsoft.
"%UV%" pip install --python .venv\Scripts\python.exe -r requirements-db.txt
pause
