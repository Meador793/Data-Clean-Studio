"""MCP server: semantic tools, validation messages, formulas, encryption at rest, tokens and OAuth 2.1."""
import asyncio
import base64
import hashlib
import json
import secrets
from urllib.parse import parse_qs, urlparse

import pytest
from starlette.testclient import TestClient

import mcp_server
from core.views import Store, ViewError, normalize_view

FIELDS = [{"key": "sku", "label": "SKU", "format": "text"}, {"key": "revenue", "label": "Revenue", "format": "currency"},
          {"key": "cost", "label": "Cost", "format": "currency"}, {"key": "margin", "label": "Margin", "format": "percent"},
          {"key": "close_date", "label": "Close date", "format": "date"}]
RECORDS = [{"sku": "A-1", "revenue": 1000, "cost": 600, "close_date": "2026-03-31"},
           {"sku": "B-2", "revenue": 0, "cost": 10, "close_date": None}]
FORMULAS = [{"target_field": "margin", "expression": "(revenue - cost) / revenue"}]


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


def test_formulas_compute_and_divide_by_zero_is_null():
    v = normalize_view("Pipeline", FIELDS, RECORDS, FORMULAS, "sku")
    assert v["records"][0]["margin"] == pytest.approx(0.4)
    assert v["records"][1]["margin"] is None


def test_errors_are_fixable_messages():
    bad = [{"sku": "A", "revenue": "$1,200", "cost": 1, "close_date": "Q1", "colour": "red"}]
    with pytest.raises(ViewError) as e:
        normalize_view("T", FIELDS, bad, None, "sku")
    msg = str(e.value)
    assert "records[0].close_date: must be ISO YYYY-MM-DD, got \"Q1\"" in msg
    assert "records[0].revenue: must be a number like 1200.5" in msg and "unknown field(s) ['colour']" in msg
    with pytest.raises(ViewError, match="appears twice"):
        normalize_view("T", FIELDS, [{"sku": "A"}, {"sku": "A"}], None, "sku")


@pytest.mark.parametrize("expr", ["__import__('os').system('x')", "revenue.__class__", "open('f')", "[1,2]", "B2 - C2"])
def test_formulas_are_sandboxed(expr):
    with pytest.raises(ViewError):
        normalize_view("T", FIELDS, RECORDS, [{"target_field": "margin", "expression": expr}], None)


def test_formula_loop_rejected():
    f = FIELDS + [{"key": "x", "label": "x", "format": "number"}]
    with pytest.raises(ViewError, match="loop"):
        normalize_view("T", f, [], [{"target_field": "margin", "expression": "x"}, {"target_field": "x", "expression": "margin"}], None)


def test_update_by_natural_key_recomputes_and_upserts(store):
    vid, _ = store.put_view(normalize_view("P", FIELDS, RECORDS, FORMULAS, "sku"))
    res = store.update_records(vid, [{"key": "A-1", "fields": {"cost": 900}}])
    assert res == {"updated": 1, "inserted": 0, "record_count": 2}
    v = store.get_view(vid)
    assert v["records"][0]["margin"] == pytest.approx(0.1) and v["version"] == 2
    with pytest.raises(ViewError, match="upsert=true"):
        store.update_records(vid, [{"key": "C-3", "fields": {"revenue": 5}}])
    assert store.update_records(vid, [{"key": "C-3", "fields": {"revenue": 5, "cost": 1}}], upsert=True)["inserted"] == 1


def test_views_encrypted_at_rest(store, tmp_path):
    store.put_view(normalize_view("Secret pipeline", FIELDS, [{"sku": "TOPSECRET-SKU", "revenue": 1}], None, None))
    raw = (tmp_path / "views.db").read_bytes() + b"".join(p.read_bytes() for p in tmp_path.glob("views.db-wal"))
    assert b"TOPSECRET-SKU" not in raw


def test_tokens_hashed_and_revocable(store, tmp_path):
    tok = store.create_token("laptop")
    assert store.check_token(tok) and not store.check_token(tok + "x")
    assert tok.encode() not in (tmp_path / "views.db").read_bytes()
    store.revoke_token(store.list_tokens()[0]["id"])
    assert not store.check_token(tok)


def test_tools_over_mcp_client(store):
    from mcp.client import Client
    server = mcp_server.build_server(store)

    async def run():
        async with Client(server) as c:
            names = {t.name for t in (await c.list_tools()).tools}
            assert {"get_view_schema", "push_spreadsheet_view", "update_records", "list_views", "get_view"} <= names
            r = await c.call_tool("push_spreadsheet_view", {"title": "Pipeline", "fields": FIELDS, "records": RECORDS,
                                                            "formulas": FORMULAS, "key_field": "sku"})
            out = json.loads(r.content[0].text)
            vid = out["view_id"]
            bad = await c.call_tool("update_records", {"view_id": vid, "updates": [{"key": "A-1", "fields": {"close_date": "Q1"}}]})
            assert bad.is_error and "must be ISO YYYY-MM-DD" in bad.content[0].text
            ok = await c.call_tool("update_records", {"view_id": vid, "updates": [{"key": "A-1", "fields": {"revenue": 2000}}]})
            assert not ok.is_error
            got = json.loads((await c.call_tool("get_view", {"view_id": vid})).content[0].text)
            assert got["records"][0]["margin"] == pytest.approx(0.7)
    asyncio.run(run())


INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
HDR = {"accept": "application/json, text/event-stream", "content-type": "application/json"}


def test_http_requires_auth_and_accepts_api_token(store):
    app, _ = mcp_server.build_http_app(store, 8765, None)
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        assert c.post("/mcp", json=INIT, headers=HDR).status_code == 401
        assert c.post("/mcp", json=INIT, headers={**HDR, "authorization": "Bearer dcs_wrong"}).status_code == 401
        tok = store.create_token("ci")
        assert c.post("/mcp", json=INIT, headers={**HDR, "authorization": f"Bearer {tok}"}).status_code == 200
        evil = TestClient(app, base_url="http://evil.example")      # DNS-rebinding protection
        assert evil.post("/mcp", json=INIT, headers={**HDR, "authorization": f"Bearer {tok}"}).status_code in (401, 403, 421)


def test_oauth_flow_with_pkce_and_pairing_code(store):
    app, issuer = mcp_server.build_http_app(store, 8765, None)
    with TestClient(app, base_url="http://127.0.0.1:8765", follow_redirects=False) as c:
        meta = c.get("/.well-known/oauth-authorization-server").json()
        assert meta["code_challenge_methods_supported"] == ["S256"]
        reg = c.post(meta["registration_endpoint"].replace(issuer, ""),
                     json={"redirect_uris": ["https://chatgpt.com/connector_platform_oauth_redirect"], "client_name": "ChatGPT",
                           "token_endpoint_auth_method": "none", "grant_types": ["authorization_code", "refresh_token"],
                           "response_types": ["code"], "scope": "dataclean"}).json()
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        r = c.get("/authorize", params={"response_type": "code", "client_id": reg["client_id"], "state": "s1",
                                        "redirect_uri": "https://chatgpt.com/connector_platform_oauth_redirect",
                                        "code_challenge": challenge, "code_challenge_method": "S256", "scope": "dataclean"})
        consent_url = r.headers["location"].replace(issuer, "")
        req = parse_qs(urlparse(consent_url).query)["req"][0]
        assert "Allow ChatGPT" in c.get(consent_url).text
        assert "wrong or expired" in c.post("/consent", data={"req": req, "code": "00000000"}).text
        code_typed = store.new_pairing_code()
        back = c.post("/consent", data={"req": req, "code": code_typed})
        q = parse_qs(urlparse(back.headers["location"]).query)
        assert q["state"] == ["s1"]
        tok = c.post("/token", data={"grant_type": "authorization_code", "code": q["code"][0], "client_id": reg["client_id"],
                                     "redirect_uri": "https://chatgpt.com/connector_platform_oauth_redirect",
                                     "code_verifier": verifier}).json()
        assert tok["token_type"].lower() == "bearer"
        assert c.post("/mcp", json=INIT, headers={**HDR, "authorization": f"Bearer {tok['access_token']}"}).status_code == 200
        again = c.post("/token", data={"grant_type": "authorization_code", "code": q["code"][0], "client_id": reg["client_id"],
                                       "redirect_uri": "https://chatgpt.com/connector_platform_oauth_redirect", "code_verifier": verifier})
        assert again.status_code == 400                                # codes are single-use
        assert not store.use_pairing_code(code_typed)                  # pairing codes are single-use
