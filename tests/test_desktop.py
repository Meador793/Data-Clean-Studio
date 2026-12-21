"""Desktop launcher: the background server starts over HTTPS on localhost only, and stops cleanly."""
import ssl
import urllib.request
from pathlib import Path

import desktop


def test_server_command_is_local_https_and_headless(tmp_path):
    cmd = desktop.server_command(1234, Path("c.crt"), Path("c.key"))
    flags = dict(zip(cmd[::1], cmd[1:]))
    assert flags["--server.address"] == "localhost" and flags["--server.headless"] == "true"
    assert flags["--server.sslCertFile"] == "c.crt" and flags["--server.port"] == "1234"


def test_server_starts_and_stops():
    proc, url = desktop.start_server()
    try:
        assert url.startswith("https://localhost:")
        desktop.wait_ready(proc, url, timeout=120)
        with urllib.request.urlopen(url, context=ssl._create_unverified_context(), timeout=5) as r:
            assert r.status == 200 and b"<html" in r.read().lower()
        try:                                   # plain HTTP must not work: the server speaks TLS only
            urllib.request.urlopen(url.replace("https", "http"), timeout=5)
            plain_ok = True
        except Exception:
            plain_ok = False
        assert not plain_ok
    finally:
        proc.terminate()
        proc.wait(15)
    assert proc.poll() is not None
