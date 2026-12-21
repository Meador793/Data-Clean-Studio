"""Encryption in transit and at rest.

In transit
- Database connections: TLS is required (and the server certificate verified) per driver,
  URLs that switch TLS off are refused, and after connecting the session itself is checked.
- Browser <-> app: HTTPS with a locally generated certificate (see `ensure_local_cert`).

At rest
- Downloads can be encrypted with a passphrase: AES-256-GCM, key from scrypt.
  File format: MAGIC | salt(16) | nonce(12) | ciphertext+tag.
- Uploaded database files are opened in memory and never written to disk (core/sources.py).

    python -m core.secure cert <dir>                      # create localhost TLS cert (used by the launchers)
    python -m core.secure decrypt <file.enc> <out> [passphrase]
"""
from __future__ import annotations

import functools
import hashlib
import os
import ssl
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAGIC = b"DCSENC1\n"
SCRYPT = dict(n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024)
LOCAL_DRIVERS = ("sqlite", "duckdb")
HTTPS_ONLY = ("snowflake", "bigquery", "databricks")
# URL settings that would turn transport encryption off or skip all checks
INSECURE = {"sslmode": {"disable", "allow", "prefer"}, "ssl": {"false", "0", "no"}, "encrypt": {"no", "false", "optional"},
            "insecure_mode": {"true", "1", "yes"}, "ssl_mode": {"disabled", "preferred"}}


class SecurityError(Exception):
    pass


# ------------------------------------------------------------------ at rest
@functools.lru_cache(maxsize=8)   # scrypt is deliberately slow; derive once per passphrase+salt
def _key(passphrase: str, salt: bytes) -> bytes:
    if len(passphrase) < 8:
        raise SecurityError("Use a passphrase of at least 8 characters")
    return hashlib.scrypt(passphrase.encode(), salt=salt, dklen=32, **SCRYPT)


def encrypt_bytes(data: bytes, passphrase: str, salt: bytes | None = None) -> bytes:
    """A fresh random nonce per call; the salt may be reused across files (it only feeds the KDF)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, nonce = salt or os.urandom(16), os.urandom(12)
    return MAGIC + salt + nonce + AESGCM(_key(passphrase, salt)).encrypt(nonce, data, MAGIC)


def decrypt_bytes(blob: bytes, passphrase: str) -> bytes:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not blob.startswith(MAGIC):
        raise SecurityError("Not a DataClean Studio encrypted file")
    salt, nonce, ct = blob[len(MAGIC):len(MAGIC) + 16], blob[len(MAGIC) + 16:len(MAGIC) + 28], blob[len(MAGIC) + 28:]
    try:
        return AESGCM(_key(passphrase, salt)).decrypt(nonce, ct, MAGIC)
    except InvalidTag:
        raise SecurityError("Wrong passphrase, or the file was modified")


# ------------------------------------------------------------------ in transit: databases
def check_url(url, verify: bool = True) -> None:
    """Refuse connection URLs that disable transport encryption."""
    for k, v in (getattr(url, "query", None) or {}).items():
        vals = v if isinstance(v, tuple) else (v,)
        bad = INSECURE.get(k.lower())
        if bad and any(str(x).lower() in bad for x in vals):
            raise SecurityError(f"The connection URL sets {k}={vals[0]}, which turns encryption off. "
                                "Remove it, or untick 'Require encrypted connection'.")
        if verify and k.lower() == "trustservercertificate" and any(str(x).lower() == "yes" for x in vals):
            raise SecurityError("TrustServerCertificate=yes skips certificate checks. Untick 'Verify server certificate' "
                                "instead if your server uses a self-signed certificate.")


def tls_settings(drivername: str, verify: bool = True, ca_file: str | None = None) -> tuple[dict, dict]:
    """(URL query additions, connect_args) that make the driver require TLS."""
    drv = drivername.lower()
    ca = ca_file or _ca_bundle()
    if drv.startswith(LOCAL_DRIVERS) or drv.startswith(HTTPS_ONLY):
        return {}, {}
    if drv.startswith("postgresql"):
        return {}, ({"sslmode": "verify-full", "sslrootcert": ca} if verify else {"sslmode": "require"})
    if drv.startswith("redshift"):
        return {}, {"ssl": True, "sslmode": "verify-full" if verify else "verify-ca"}
    if drv.startswith("mysql") or drv.startswith("mariadb"):
        ctx = ssl.create_default_context(cafile=ca)
        if not verify:
            ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE   # still encrypted, just not authenticated
        return {}, {"ssl": ctx}
    if drv.startswith("mssql"):
        return {"Encrypt": "yes", "TrustServerCertificate": "no" if verify else "yes"}, {}
    if drv.startswith("oracle"):
        return {}, {"protocol": "tcps", "ssl_server_dn_match": verify}
    raise SecurityError(f"Don't know how to require TLS for '{drivername}'. Untick 'Require encrypted connection' "
                        "only if this database is on a network you trust.")


def _ca_bundle() -> str | None:
    try:
        import certifi
        return certifi.where()
    except ImportError:
        return ssl.get_default_verify_paths().cafile


def describe_transport(engine) -> str:
    """Ask the database whether this session is encrypted. Raises if it clearly is not."""
    name = engine.dialect.name
    drv = engine.url.drivername
    if drv.startswith(LOCAL_DRIVERS):
        return "Local file: no network connection"
    if drv.startswith(HTTPS_ONLY):
        return "HTTPS (TLS) — the driver only talks HTTPS"
    queries = {"postgresql": "SELECT ssl, version, cipher FROM pg_stat_ssl WHERE pid = pg_backend_pid()",
               "mysql": "SHOW SESSION STATUS LIKE 'Ssl_cipher'",
               "mssql": "SELECT encrypt_option FROM sys.dm_exec_connections WHERE session_id = @@SPID",
               "oracle": "SELECT SYS_CONTEXT('USERENV', 'NETWORK_PROTOCOL') FROM DUAL"}
    q = queries.get(name if not drv.startswith("redshift") else "")
    if not q:
        return "TLS required by driver settings"
    try:
        with engine.connect() as conn:
            row = _fetchone(conn, q)
    except Exception:
        return "TLS required by driver settings (the server did not allow the check query)"
    if name == "postgresql":
        ok, detail = bool(row and row[0]), f"{row[1]} {row[2]}" if row else ""
    elif name == "mysql":
        ok, detail = bool(row and row[1]), row[1] if row else ""
    elif name == "mssql":
        ok, detail = bool(row and str(row[0]).upper() == "TRUE"), "SQL Server encrypted session"
    else:
        ok, detail = bool(row and str(row[0]).lower() == "tcps"), "Oracle TCPS"
    if not ok:
        raise SecurityError("The database accepted the connection without encryption. Disconnected.")
    return f"Encrypted (TLS): {detail}"


def _fetchone(conn, q):
    cur = conn.connection.cursor()
    cur.execute(q)
    return cur.fetchone()


# ------------------------------------------------------------------ in transit: browser <-> app
def ensure_local_cert(folder: Path) -> tuple[Path, Path]:
    """Create a self-signed certificate for localhost (once). The key file is readable by the owner only."""
    folder.mkdir(parents=True, exist_ok=True)
    cert, key = folder / "localhost.crt", folder / "localhost.key"
    if cert.exists() and key.exists():
        return cert, key
    from ipaddress import IPv4Address
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    k = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    c = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5))
         .not_valid_after(now + timedelta(days=825))
         .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(IPv4Address("127.0.0.1"))]),
                        critical=False)
         .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
         .sign(k, hashes.SHA256()))
    key.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
    os.chmod(key, 0o600)
    cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
    return cert, key


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "cert":
        print(*ensure_local_cert(Path(sys.argv[2])))
    elif len(sys.argv) >= 4 and sys.argv[1] == "decrypt":
        import getpass
        pw = sys.argv[4] if len(sys.argv) > 4 else getpass.getpass("Passphrase: ")
        Path(sys.argv[3]).write_bytes(decrypt_bytes(Path(sys.argv[2]).read_bytes(), pw))
        print(f"Decrypted to {sys.argv[3]}")
    else:
        sys.exit(__doc__)
