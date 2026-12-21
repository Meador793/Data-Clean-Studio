#!/bin/bash
# DataClean Studio launcher for macOS (__ARCH_LABEL__ build).
cd "$(dirname "$0")" || exit 1
if [ "$(uname -m)" != "__ARCH__" ]; then
  echo "This is the __ARCH_LABEL__ build, but this Mac is $(uname -m)."
  echo "Download the other macOS zip from the Releases page."
  read -r -p "Press Return to close." _; exit 1
fi
# Downloaded files are quarantined by Gatekeeper; clear it for this folder only (the user already chose to open it).
xattr -dr com.apple.quarantine . 2>/dev/null
export UV_PYTHON_INSTALL_DIR="$PWD/.python" UV_CACHE_DIR="$PWD/.uv-cache" UV_PYTHON_PREFERENCE=only-managed
UV="$PWD/bin/uv"
fail() { echo; echo "Setup failed. Check your internet connection and run this again."; read -r -p "Press Return to close." _; exit 1; }

if [ ! -x .venv/bin/python ]; then
  echo "First run: downloading Python and setting up DataClean Studio. This takes a few minutes and needs internet."
  "$UV" venv --python 3.12 .venv || fail
fi
if ! cmp -s requirements.txt .venv/.deps-ok; then
  echo "Installing packages..."
  "$UV" pip install --python .venv/bin/python -r requirements.txt || fail
  cp requirements.txt .venv/.deps-ok
fi
# Streamlit otherwise stops at an "Email:" prompt on its very first run
[ -f ~/.streamlit/credentials.toml ] || { mkdir -p ~/.streamlit && printf '[general]\nemail = ""\n' > ~/.streamlit/credentials.toml; }
.venv/bin/python -m core.secure cert workspace/tls >/dev/null || fail
echo "Your browser may warn about a self-signed certificate: click Show Details / Advanced, then visit localhost. The connection is encrypted."
echo "Starting DataClean Studio. Your browser will open. Keep this window open while you use the app."
exec .venv/bin/python -m streamlit run app.py --server.sslCertFile workspace/tls/localhost.crt --server.sslKeyFile workspace/tls/localhost.key
