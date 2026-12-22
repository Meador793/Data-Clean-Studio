"""Run DataClean Studio as desktop software: a background server plus a native app window.

    python desktop.py

The window is the system web view (Edge WebView2 on Windows, WebKit on macOS), so there is no browser,
no address bar and no certificate warning. The server listens on this computer only, over HTTPS with
the app's own certificate, and stops when the window closes. Without a GUI toolkit it falls back to the
default browser.
"""
from __future__ import annotations

import os
import socket
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parent
WORK = APP / "workspace"


def free_port(preferred: int = 8601) -> int:
    """The same port each launch when possible, so view links handed out by the MCP server keep working."""
    for want in (preferred, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", want))
            except OSError:
                continue
            return s.getsockname()[1]
    raise RuntimeError("no free local port")


def server_command(port: int, cert: Path, key: Path) -> list[str]:
    return [sys.executable, "-m", "streamlit", "run", str(APP / "app.py"),
            "--server.headless", "true", "--server.address", "localhost", "--server.port", str(port),
            "--server.sslCertFile", str(cert), "--server.sslKeyFile", str(key), "--browser.gatherUsageStats", "false"]


def start_server() -> tuple[subprocess.Popen, str]:
    sys.path.insert(0, str(APP))
    from core.secure import ensure_local_cert
    WORK.mkdir(exist_ok=True)
    cert, key = ensure_local_cert(WORK / "tls")
    port = free_port()
    log = open(WORK / "app.log", "w", encoding="utf-8")
    proc = subprocess.Popen(server_command(port, cert, key), cwd=APP, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=0x08000000 if os.name == "nt" else 0)   # CREATE_NO_WINDOW: no console flash
    url = f"https://localhost:{port}"
    (WORK / "ui_url.txt").write_text(url)     # deep links returned by mcp_server.py
    return proc, url


def wait_ready(proc: subprocess.Popen, url: str, timeout: float = 90) -> None:
    probe = ssl._create_unverified_context()   # readiness probe to our own localhost server only; carries no data
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"The app server stopped. See {WORK / 'app.log'}")
        try:
            with urllib.request.urlopen(f"{url}/_stcore/health", context=probe, timeout=2) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.4)
    raise RuntimeError(f"The app server did not start within {timeout:.0f}s. See {WORK / 'app.log'}")


def alert(msg: str) -> None:
    """Show an error even when started without a console (pythonw / Finder)."""
    print(msg, file=sys.stderr)
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, msg, "DataClean Studio", 0x10)
        elif sys.platform == "darwin":
            subprocess.run(["osascript", "-e", f'display alert "DataClean Studio" message {msg!r}'], check=False)
    except Exception:
        pass


def main() -> None:
    try:
        run()
    except Exception as e:
        alert(f"DataClean Studio could not start: {e}")
        sys.exit(1)


def run() -> None:
    proc, url = start_server()
    try:
        wait_ready(proc, url)
        try:
            import webview
            webview.settings["ALLOW_DOWNLOADS"] = True          # export buttons save files
            # The window only ever loads this app's own localhost page (external links open in the browser),
            # so accepting its self-signed certificate here doesn't weaken anything else.
            webview.settings["IGNORE_SSL_ERRORS"] = True
            webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
            webview.create_window("DataClean Studio", url, width=1440, height=920, min_size=(1000, 680))
            webview.start(private_mode=False)
        except Exception as e:    # no GUI toolkit (e.g. some Linux setups): use the browser instead
            import webbrowser
            print(f"Opening in your browser instead of an app window ({e}).")
            webbrowser.open(url)
            proc.wait()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
