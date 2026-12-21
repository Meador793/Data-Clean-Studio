@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat || (echo Run run_windows.bat once first. & pause & exit /b 1)
echo Installing llama-cpp-python (CPU build, no compiler needed)...
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
echo.
echo Done. Put .gguf model files in the "models" folder, or upload one in the AI assistant tab.
pause
