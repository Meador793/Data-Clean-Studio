#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  . .venv/bin/activate
  python -m pip install --upgrade pip
  pip install -r requirements.txt
else
  . .venv/bin/activate
fi
# Streamlit otherwise stops at an "Email:" prompt on its very first run
[ -f ~/.streamlit/credentials.toml ] || { mkdir -p ~/.streamlit && printf '[general]\nemail = ""\n' > ~/.streamlit/credentials.toml; }
python -m core.secure cert workspace/tls >/dev/null
echo "Your browser may warn about a self-signed certificate: choose Advanced, then continue to localhost. The connection is encrypted."
exec streamlit run app.py --server.sslCertFile workspace/tls/localhost.crt --server.sslKeyFile workspace/tls/localhost.key
