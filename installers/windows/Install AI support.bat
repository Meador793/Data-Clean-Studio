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
echo Installing llama-cpp-python (CPU build) for local GGUF models...
"%UV%" pip install --python .venv\Scripts\python.exe llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
echo.
echo Done. Put .gguf model files in the "models" folder, or upload one in the AI assistant tab.
pause
