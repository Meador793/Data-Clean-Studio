"""Build the downloadable installers into dist/.

    python installers/build.py [--version 0.1.7]

Produces:
  DataCleanStudio-windows-portable.zip     unzip anywhere, run "Start DataClean Studio.bat"
  DataCleanStudio-macos-apple-silicon.zip  M1/M2/M3/M4 Macs
  DataCleanStudio-macos-intel.zip          Intel Macs
  DataCleanStudio-windows-setup.exe        Windows installer (needs NSIS's makensis: apt install nsis / choco install nsis)

Each package bundles the uv binary for its platform (from PyPI), so users need no Python:
the first launch downloads Python 3.12 and the packages into the app folder.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
UV_VERSION = "0.14.0"
APP_ITEMS = ["app.py", "desktop.py", "mcp_server.py", "pipeline.py", "run_recipe.py", "assets", "core", "guides", "samples", "models", ".streamlit", "README.md", "VERSION",
             "requirements.txt", "requirements-db.txt", "requirements-ai.txt"]
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "*.sqlite", "*.gguf")
TARGETS = {
    "windows": dict(zip="windows-portable", wheel="win_amd64", uv="uv.exe", launchers="windows"),
    "macos-arm64": dict(zip="macos-apple-silicon", wheel="macosx_11_0_arm64", uv="uv", launchers="macos",
                        arch="arm64", label="Apple Silicon", llama="https://abetlen.github.io/llama-cpp-python/whl/metal"),
    "macos-x86_64": dict(zip="macos-intel", wheel="macosx_10_12_x86_64", uv="uv", launchers="macos",
                         arch="x86_64", label="Intel", llama="https://abetlen.github.io/llama-cpp-python/whl/cpu"),
}
TOP = "DataClean Studio"


def fetch_uv(wheel_platform: str, name: str, dest: Path):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-m", "pip", "download", f"uv=={UV_VERSION}", "--no-deps", "--only-binary=:all:",
                        "--platform", wheel_platform, "--python-version", "3.12", "-d", tmp, "-q"], check=True)
        whl = next(Path(tmp).glob("uv-*.whl"))
        with zipfile.ZipFile(whl) as z:
            member = next(n for n in z.namelist() if n.endswith(f"/scripts/{name}"))
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(member))
    dest.chmod(0o755)


def stage(target: str, cfg: dict) -> Path:
    out = DIST / "stage" / target
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for item in APP_ITEMS:
        src = ROOT / item
        (shutil.copytree(src, out / item, ignore=SKIP) if src.is_dir() else shutil.copy2(src, out / item))
    for f in (ROOT / "installers" / cfg["launchers"]).iterdir():
        if f.suffix not in (".bat", ".command"):
            continue
        text = f.read_text(encoding="utf-8")
        if f.suffix == ".command":
            text = (text.replace("__ARCH_LABEL__", cfg["label"]).replace("__ARCH__", cfg["arch"])
                    .replace("__LLAMA_INDEX__", cfg["llama"]))
            assert "__" not in text.replace("__name__", ""), f"unreplaced placeholder in {f.name}"
            (out / f.name).write_bytes(text.replace("\r\n", "\n").encode())
            (out / f.name).chmod(0o755)
        else:
            (out / f.name).write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode())  # cmd.exe wants CRLF
    fetch_uv(cfg["wheel"], cfg["uv"], out / "bin" / cfg["uv"])
    return out


def make_zip(folder: Path, path: Path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(folder.rglob("*")):
            arc = f"{TOP}/{f.relative_to(folder).as_posix()}"
            info = zipfile.ZipInfo.from_file(f, arc)
            if f.is_file():
                mode = 0o755 if (f.suffix == ".command" or f.name == "uv") else 0o644
                info.external_attr = (0o100000 | mode) << 16      # keeps launchers executable after unzip on macOS
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=(ROOT / "VERSION").read_text().strip())
    ap.add_argument("--only", choices=list(TARGETS))
    a = ap.parse_args()
    DIST.mkdir(exist_ok=True)
    for target, cfg in TARGETS.items():
        if a.only and target != a.only:
            continue
        folder = stage(target, cfg)
        z = DIST / f"DataCleanStudio-{cfg['zip']}.zip"   # stable names: the website links to releases/latest/download/
        make_zip(folder, z)
        print(f"{z.name}: {z.stat().st_size / 1e6:.1f} MB")
        if target == "windows":
            build_setup(folder, a.version)


def build_setup(folder: Path, version: str):
    makensis = shutil.which("makensis")
    if not makensis:
        print("makensis not found: skipping windows-setup.exe (install NSIS to build it)")
        return
    exe = DIST / "DataCleanStudio-windows-setup.exe"
    subprocess.run([makensis, "-V2", f"-DVERSION={version}", f"-DSTAGE={folder}", f"-DOUTFILE={exe}",
                    str(ROOT / "installers" / "windows" / "DataCleanStudio.nsi")], check=True)
    print(f"{exe.name}: {exe.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
