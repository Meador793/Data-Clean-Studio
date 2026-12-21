@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat || (echo Run run_windows.bat once first. & pause & exit /b 1)
echo Installing database drivers from requirements-db.txt (edit it to skip ones you don't need)...
pip install -r requirements-db.txt
pause
