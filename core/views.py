"""Views pushed by AI assistants over MCP: semantic objects (fields + typed records), not grid cells.

- Strict validation with fixable error messages (an assistant reads them and retries).
- Declarative formulas over field names (margin = (revenue - cost) / revenue), evaluated safely here.
- Encrypted at rest: view payloads are AES-256-GCM sealed in SQLite with a per-install key.
- API tokens and OAuth secrets are stored only as SHA-256 hashes.
"""
from __future__ import annotations

import ast
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import date
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent / "workspace"
FORMATS = ["text", "number", "currency", "percent", "date"]
MAX_RECORDS, MAX_FIELDS, MAX_ERRORS = 50_000, 200, 15
KEY_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SCOPE = "dataclean"


class ViewError(Exception):
    """Validation problems, phrased so the caller can fix them."""

    def __init__(self, problems: list[str]):
        self.problems = problems[:MAX_ERRORS]
        more = f" (+{len(problems) - MAX_ERRORS} more)" if len(problems) > MAX_ERRORS else ""
        super().__init__("Fix these and send again:\n- " + "\n- ".join(self.problems) + more)


# ------------------------------------------------------------------ formulas
_FUNCS = {"round": round, "abs": abs, "min": min, "max": max}
_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: None if b == 0 else a / b, ast.Mod: lambda a, b: None if b == 0 else a % b,
        ast.Pow: lambda a, b: a ** b}
_CMP = {ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b,
        ast.GtE: lambda a, b: a >= b, ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b}


def parse_formula(expr: str, fields: set[str]) -> tuple[ast.Expression, set[str]]:
    """Parse a named-field expression; only arithmetic, comparisons, `x if c else y` and round/abs/min/max."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ViewError([f"formula '{expr}' is not valid: {e.msg}. Use field names and + - * / ( ), e.g. (revenue - cost) / revenue"])
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if node.id in _FUNCS:
                continue
            if node.id not in fields:
                raise ViewError([f"formula '{expr}' uses '{node.id}', which is not a field. Fields: {', '.join(sorted(fields))}"])
            names.add(node.id)
        elif isinstance(node, ast.Call):
            if not (isinstance(node.func, ast.Name) and node.func.id in _FUNCS) or node.keywords:
                raise ViewError([f"formula '{expr}': only round, abs, min and max can be called"])
        elif not isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Compare, ast.BoolOp, ast.IfExp,
                                   ast.Load, ast.operator, ast.unaryop, ast.cmpop, ast.boolop)) \
                or (isinstance(node, ast.BinOp) and type(node.op) not in _BIN) \
                or (isinstance(node, ast.Constant) and not isinstance(node.value, (int, float, bool))):
            raise ViewError([f"formula '{expr}' uses something other than numbers, field names and arithmetic"])
    return tree, names


def evaluate(tree: ast.Expression, rec: dict):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return rec.get(n.id)
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return None if v is None else (-v if isinstance(n.op, ast.USub) else (not v) if isinstance(n.op, ast.Not) else v)
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            return None if a is None or b is None else _BIN[type(n.op)](a, b)
        if isinstance(n, ast.Compare):
            left = ev(n.left)
            for op, right in zip(n.ops, n.comparators):
                r = ev(right)
                if left is None or r is None or not _CMP[type(op)](left, r):
                    return False if left is not None and r is not None else None
                left = r
            return True
        if isinstance(n, ast.BoolOp):
            vals = [ev(v) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.IfExp):
            return ev(n.body) if ev(n.test) else ev(n.orelse)
        if isinstance(n, ast.Call):
            args = [ev(a) for a in n.args]
            return None if any(a is None for a in args) else _FUNCS[n.func.id](*args)
        raise ValueError("unsupported")
    try:
        out = ev(tree)
    except (ArithmeticError, TypeError, ValueError):
        return None
    return float(out) if isinstance(out, (int, float)) and not isinstance(out, bool) else out


def _formula_order(formulas: list[dict], fields: dict) -> list[tuple[str, ast.Expression]]:
    parsed, deps = {}, {}
    for f in formulas:
        tgt, expr = f.get("target_field"), str(f.get("expression", ""))
        if tgt not in fields:
            raise ViewError([f"formula target_field '{tgt}' is not a field; add it to fields first"])
        if fields[tgt]["format"] not in ("number", "currency", "percent"):
            raise ViewError([f"formula target_field '{tgt}' must be number, currency or percent, not {fields[tgt]['format']}"])
        parsed[tgt], deps[tgt] = parse_formula(expr, set(fields))
    order, seen, stack = [], set(), set()

    def visit(t):
        if t in seen:
            return
        if t in stack:
            raise ViewError([f"formulas refer to each other in a loop around '{t}'"])
        stack.add(t)
        for d in deps[t]:
            if d in parsed:
                visit(d)
        stack.discard(t)
        seen.add(t)
        order.append((t, parsed[t]))
    for t in parsed:
        visit(t)
    return order


# ------------------------------------------------------------------ validation
def _check_value(fmt: str, v, where: str, problems: list[str]):
    if v is None:
        return None
    if fmt in ("number", "currency", "percent"):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            hint = " (percent is a fraction: send 0.15 for 15%)" if fmt == "percent" else " (send a plain JSON number, no symbols or thousands separators)"
            problems.append(f"{where}: must be a number like 1200.5, got {json.dumps(v)}{hint}")
            return None
        if v != v or v in (float("inf"), float("-inf")):
            problems.append(f"{where}: must be a finite number")
        return v
    if fmt == "date":
        if not isinstance(v, str) or not ISO_DATE.match(v):
            problems.append(f"{where}: must be ISO YYYY-MM-DD, got {json.dumps(v)}")
            return None
        try:
            date.fromisoformat(v)
        except ValueError:
            problems.append(f"{where}: {v} is not a real date")
        return v
    if isinstance(v, (dict, list)):
        problems.append(f"{where}: must be text, got a {type(v).__name__}")
        return None
    return str(v)


def normalize_view(title: str, fields: list, records: list, formulas: list | None, key_field: str | None) -> dict:
    p: list[str] = []
    if not isinstance(title, str) or not title.strip():
        p.append("title: required, e.g. 'Q3 pipeline by region'")
    if not isinstance(fields, list) or not fields:
        raise ViewError(p + ["fields: send at least one {key, label, format}"])
    if len(fields) > MAX_FIELDS:
        p.append(f"fields: at most {MAX_FIELDS}")
    fmap = {}
    for i, f in enumerate(fields):
        if not isinstance(f, dict):
            p.append(f"fields[{i}]: must be an object with key, label, format")
            continue
        k, fmt = f.get("key"), f.get("format")
        if not isinstance(k, str) or not KEY_RE.match(k):
            p.append(f"fields[{i}].key: {json.dumps(k)} must be snake_case letters/digits/_ (e.g. 'close_date')")
            continue
        if k in fmap:
            p.append(f"fields[{i}].key: '{k}' is repeated")
        if fmt not in FORMATS:
            p.append(f"fields[{i}].format: {json.dumps(fmt)} must be one of {', '.join(FORMATS)}")
        fmap[k] = {"key": k, "label": str(f.get("label") or k), "format": fmt,
                   **({"currency_code": str(f["currency_code"])[:3].upper()} if f.get("currency_code") else {}),
                   **({"decimals": int(f["decimals"])} if isinstance(f.get("decimals"), int) else {}),
                   **({"source_formula": str(f["source_formula"])[:500]} if f.get("source_formula") else {})}
    if key_field is not None and key_field not in fmap:
        p.append(f"key_field: '{key_field}' is not one of the fields")
    if p:
        raise ViewError(p)
    order = _formula_order(formulas or [], fmap)
    if not isinstance(records, list):
        raise ViewError(["records: must be an array of objects"])
    if len(records) > MAX_RECORDS:
        raise ViewError([f"records: at most {MAX_RECORDS:,} per push; send the rest with update_records(upsert=true)"])
    out, seen = [], set()
    for i, r in enumerate(records):
        if not isinstance(r, dict):
            p.append(f"records[{i}]: must be an object keyed by field key")
            continue
        unknown = [k for k in r if k not in fmap and k != "_id"]
        if unknown:
            p.append(f"records[{i}]: unknown field(s) {unknown}. Allowed: {', '.join(fmap)}")
        rec = {"_id": str(r.get("_id") or secrets.token_hex(6))}
        for k, f in fmap.items():
            rec[k] = _check_value(f["format"], r.get(k), f"records[{i}].{k}", p)
        if key_field:
            kv = rec.get(key_field)
            if kv is None:
                p.append(f"records[{i}].{key_field}: key_field can't be empty")
            elif kv in seen:
                p.append(f"records[{i}].{key_field}: {json.dumps(kv)} appears twice; key_field values must be unique")
            seen.add(kv)
        out.append(rec)
        if len(p) > MAX_ERRORS * 3:
            break
    if p:
        raise ViewError(p)
    for rec in out:
        for tgt, tree in order:
            rec[tgt] = evaluate(tree, rec)
    return {"title": title.strip()[:200], "fields": list(fmap.values()), "records": out, "key_field": key_field,
            "formulas": [{"target_field": t, "expression": next(f["expression"] for f in formulas if f["target_field"] == t)}
                         for t, _ in order]}


# ------------------------------------------------------------------ store
def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


class Store:
    def __init__(self, folder: Path | None = None):
        folder = folder or WORKSPACE
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "views.db"
        self._key = self._load_key(folder / "views.key")
        self._lock = threading.RLock()  # update_records holds it while calling put_view
        with self._db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS views (id TEXT PRIMARY KEY, title TEXT, updated REAL, version INTEGER, payload BLOB);
            CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, view_id TEXT, kind TEXT, ts REAL);
            CREATE TABLE IF NOT EXISTS tokens (id TEXT PRIMARY KEY, name TEXT, hash TEXT UNIQUE, created REAL, last_used REAL, revoked INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS oauth (k TEXT PRIMARY KEY, kind TEXT, data TEXT, expires REAL);
            """)

    @staticmethod
    def _load_key(path: Path) -> bytes:
        # shortcut: key file readable only by this OS user; move it to the OS keychain if the device is shared
        if not path.exists():
            path.write_bytes(os.urandom(32))
            os.chmod(path, 0o600)
        return path.read_bytes()

    def _db(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL")
        return c

    def _seal(self, obj) -> bytes:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        n = os.urandom(12)
        return n + AESGCM(self._key).encrypt(n, json.dumps(obj).encode(), b"view")

    def _open(self, blob: bytes):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        return json.loads(AESGCM(self._key).decrypt(blob[:12], blob[12:], b"view"))

    # views
    def put_view(self, view: dict, view_id: str | None = None) -> tuple[str, int]:
        with self._lock, self._db() as c:
            if view_id:
                row = c.execute("SELECT version FROM views WHERE id=?", (view_id,)).fetchone()
                if not row:
                    raise ViewError([f"view_id '{view_id}' doesn't exist; omit view_id to create a new view (see list_views)"])
                ver = row[0] + 1
            else:
                view_id, ver = "v_" + secrets.token_hex(5), 1
            c.execute("INSERT OR REPLACE INTO views VALUES (?,?,?,?,?)", (view_id, view["title"], time.time(), ver, self._seal(view)))
            c.execute("INSERT INTO events (view_id, kind, ts) VALUES (?,?,?)", (view_id, "replaced" if ver > 1 else "created", time.time()))
        return view_id, ver

    def get_view(self, view_id: str) -> dict:
        with self._db() as c:
            row = c.execute("SELECT payload, version, updated FROM views WHERE id=?", (view_id,)).fetchone()
        if not row:
            raise ViewError([f"view_id '{view_id}' doesn't exist (see list_views)"])
        return {**self._open(row[0]), "view_id": view_id, "version": row[1], "updated": row[2]}

    def list_views(self) -> list[dict]:
        with self._db() as c:
            rows = c.execute("SELECT id, title, version, updated FROM views ORDER BY updated DESC").fetchall()
        return [{"view_id": r[0], "title": r[1], "version": r[2], "updated": r[3]} for r in rows]

    def delete_view(self, view_id: str):
        with self._lock, self._db() as c:
            c.execute("DELETE FROM views WHERE id=?", (view_id,))
            c.execute("INSERT INTO events (view_id, kind, ts) VALUES (?,?,?)", (view_id, "deleted", time.time()))

    def last_event(self) -> int:
        with self._db() as c:
            return c.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]

    def events_since(self, seq: int) -> list[dict]:
        with self._db() as c:
            return [{"seq": r[0], "view_id": r[1], "kind": r[2]} for r in
                    c.execute("SELECT seq, view_id, kind FROM events WHERE seq > ? ORDER BY seq", (seq,))]

    def update_records(self, view_id: str, updates: list[dict], upsert: bool = False) -> dict:
        with self._lock:
            v = self.get_view(view_id)
            fmap = {f["key"]: f for f in v["fields"]}
            kf = v.get("key_field")
            by_id = {r["_id"]: r for r in v["records"]}
            by_key = {r.get(kf): r for r in v["records"]} if kf else {}
            p, changed, inserted = [], 0, 0
            for i, u in enumerate(updates if isinstance(updates, list) else []):
                if not isinstance(u, dict) or not isinstance(u.get("fields"), dict):
                    p.append(f"updates[{i}]: send {{'id' or 'key', 'fields': {{...}}}}")
                    continue
                target = by_id.get(u.get("id")) if u.get("id") else by_key.get(u.get("key")) if "key" in u else None
                if "key" in u and not kf:
                    p.append(f"updates[{i}].key: this view has no key_field; use 'id' (the _id from get_view)")
                    continue
                if target is None and not upsert:
                    p.append(f"updates[{i}]: no record with {'id' if u.get('id') else kf} {json.dumps(u.get('id') or u.get('key'))}; "
                             "set upsert=true to insert it")
                    continue
                unknown = [k for k in u["fields"] if k not in fmap]
                if unknown:
                    p.append(f"updates[{i}].fields: unknown field(s) {unknown}. Allowed: {', '.join(fmap)}")
                    continue
                vals = {k: _check_value(fmap[k]["format"], val, f"updates[{i}].fields.{k}", p) for k, val in u["fields"].items()}
                if target is None:
                    target = {"_id": secrets.token_hex(6), **{k: None for k in fmap}}
                    if kf:
                        target[kf] = u.get("key")
                    v["records"].append(target)
                    inserted += 1
                    by_id[target["_id"]] = target
                    if kf:
                        by_key[target[kf]] = target
                target.update(vals)
                changed += 1
            if p:
                raise ViewError(p)
            normalized = normalize_view(v["title"], v["fields"], v["records"], v.get("formulas"), kf)  # recheck + recompute
            self.put_view(normalized, view_id)
        return {"updated": changed - inserted, "inserted": inserted, "record_count": len(normalized["records"])}

    # API tokens (per workspace)
    def create_token(self, name: str) -> str:
        tok = "dcs_" + secrets.token_urlsafe(32)
        with self._db() as c:
            c.execute("INSERT INTO tokens (id, name, hash, created) VALUES (?,?,?,?)",
                      (secrets.token_hex(4), name.strip()[:60] or "token", _h(tok), time.time()))
        return tok

    def list_tokens(self) -> list[dict]:
        with self._db() as c:
            return [{"id": r[0], "name": r[1], "created": r[2], "last_used": r[3]} for r in
                    c.execute("SELECT id, name, created, last_used FROM tokens WHERE revoked=0 ORDER BY created DESC")]

    def revoke_token(self, token_id: str):
        with self._db() as c:
            c.execute("UPDATE tokens SET revoked=1 WHERE id=?", (token_id,))

    def check_token(self, tok: str) -> bool:
        if not tok.startswith("dcs_"):
            return False
        with self._db() as c:
            row = c.execute("SELECT id FROM tokens WHERE hash=? AND revoked=0", (_h(tok),)).fetchone()
            if row:
                c.execute("UPDATE tokens SET last_used=? WHERE id=?", (time.time(), row[0]))
        return bool(row)

    # OAuth records (clients, pending approvals, codes, tokens); secrets stored hashed
    def oauth_put(self, kind: str, key: str, data: dict, ttl: float | None = None, hash_key: bool = True):
        with self._db() as c:
            c.execute("INSERT OR REPLACE INTO oauth VALUES (?,?,?,?)",
                      (f"{kind}:{_h(key) if hash_key else key}", kind, json.dumps(data), time.time() + ttl if ttl else None))

    def oauth_get(self, kind: str, key: str, hash_key: bool = True) -> dict | None:
        with self._db() as c:
            row = c.execute("SELECT data, expires FROM oauth WHERE k=?", (f"{kind}:{_h(key) if hash_key else key}",)).fetchone()
        if not row or (row[1] and row[1] < time.time()):
            return None
        return json.loads(row[0])

    def oauth_del(self, kind: str, key: str, hash_key: bool = True):
        with self._db() as c:
            c.execute("DELETE FROM oauth WHERE k=?", (f"{kind}:{_h(key) if hash_key else key}",))

    # one-time pairing code the user types on the OAuth consent page
    def new_pairing_code(self) -> str:
        code = f"{secrets.randbelow(10**8):08d}"
        self.oauth_put("pairing", "current", {"hash": _h(code), "tries": 0}, ttl=600, hash_key=False)
        return code

    def use_pairing_code(self, code: str) -> bool:
        rec = self.oauth_get("pairing", "current", hash_key=False)
        if not rec or rec["tries"] >= 5:
            return False
        ok = hmac.compare_digest(rec["hash"], _h(code.strip().replace(" ", "")))
        if ok:
            self.oauth_del("pairing", "current", hash_key=False)        # one-time
        else:
            rec["tries"] += 1
            self.oauth_put("pairing", "current", rec, ttl=600, hash_key=False)
        return ok


def ui_url() -> str | None:
    p = WORKSPACE / "ui_url.txt"
    return p.read_text().strip() if p.exists() else None
