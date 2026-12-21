#!/bin/bash
cd "$(dirname "$0")" || exit 1
export UV_PYTHON_INSTALL_DIR="$PWD/.python" UV_CACHE_DIR="$PWD/.uv-cache"
if [ ! -x .venv/bin/python ]; then
  echo "Start DataClean Studio once first, then run this."; read -r -p "Press Return to close." _; exit 1
fi
echo "Installing database drivers listed in requirements-db.txt (edit it to skip ones you don't need)..."
echo "SQL Server also needs: brew install unixodbc msodbcsql18"
"$PWD/bin/uv" pip install --python .venv/bin/python -r requirements-db.txt
read -r -p "Press Return to close." _
