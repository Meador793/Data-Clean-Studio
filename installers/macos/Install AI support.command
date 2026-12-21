#!/bin/bash
cd "$(dirname "$0")" || exit 1
export UV_PYTHON_INSTALL_DIR="$PWD/.python" UV_CACHE_DIR="$PWD/.uv-cache"
if [ ! -x .venv/bin/python ]; then
  echo "Start DataClean Studio once first, then run this."; read -r -p "Press Return to close." _; exit 1
fi
echo "Installing llama-cpp-python for local GGUF models (__ARCH_LABEL__)..."
# Apple Silicon: prebuilt Metal (GPU) wheels. Intel: CPU wheels; if none fits, pip builds from source (needs Xcode Command Line Tools).
"$PWD/bin/uv" pip install --python .venv/bin/python llama-cpp-python --extra-index-url __LLAMA_INDEX__
echo; echo "Done. Put .gguf model files in the \"models\" folder, or upload one in the AI assistant tab."
read -r -p "Press Return to close." _
