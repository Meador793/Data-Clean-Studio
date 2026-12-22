"""DataClean Studio MCP server: AI assistants push clean, structured views into the app.

    python mcp_server.py stdio                       # Claude Desktop/Code, Copilot (VS Code), Gemini CLI: no network at all
    python mcp_server.py http [--port 8765]          # local HTTP on 127.0.0.1, API token or OAuth required
    python mcp_server.py http --public-url https://abc.trycloudflare.com
                                                     # behind an HTTPS tunnel, for Claude.ai web, ChatGPT, Copilot Studio
    python mcp_server.py token "my laptop"           # create a per-workspace API token (shown once)

Tools are semantic (views, fields, records), not cell coordinates.
"""
from __future__ import annotations

import argparse
import asyncio
import html
import json
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server import MCPServer                                       # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError                   # noqa: E402

from core.views import FORMATS, MAX_RECORDS, SCOPE, Store, ViewError, normalize_view, ui_url  # noqa: E402

INSTRUCTIONS = """DataClean Studio renders views (titled tables of typed records), not spreadsheet grids.
Call get_view_schema first. Send numbers as JSON numbers (no $ or commas), percents as fractions (0.15),
dates as YYYY-MM-DD. Evaluate spreadsheet formulas yourself and send results; if a column is derived from
other columns, also send it as a named formula (e.g. margin = (revenue - cost) / revenue) so the app
recalculates it when values change. Use update_records for follow-up edits instead of re-sending the view."""


def deep_link(view_id: str) -> str:
    base = ui_url()
    return f"{base}/?view={view_id}" if base else f"Open DataClean Studio → AI views → {view_id}"


def build_server(store: Store, auth=None, provider=None) -> MCPServer:
    mcp = MCPServer("DataClean Studio", instructions=INSTRUCTIONS, auth=auth, auth_server_provider=provider)

    def fail(e: ViewError):
        raise ToolError(str(e))

    @mcp.tool()
    def get_view_schema(view_id: str | None = None) -> dict:
        """Formats, limits and formula rules this app supports. Pass view_id to also get that view's fields,
        key_field and formulas, so you can map messy spreadsheet columns onto them exactly."""
        out = {
            "formats": {"text": "string", "number": "JSON number", "currency": "JSON number; optional currency_code like 'USD'",
                        "percent": "JSON number as a fraction: 0.15 means 15%", "date": "string YYYY-MM-DD"},
            "field_key_rule": "snake_case: lowercase letters, digits, underscore; start with a letter or _",
            "optional_field_properties": {"currency_code": "ISO code", "decimals": "integer display precision",
                                          "source_formula": "original spreadsheet formula, kept for traceability"},
            "null": "send null for a missing value; never use placeholders like 'N/A' or 0",
            "key_field": "optional natural key (e.g. sku, account_name); unique and non-empty; lets update_records patch by key",
            "formulas": {"syntax": "field names with + - * / % ** ( ), comparisons, `a if cond else b`, round/abs/min/max",
                         "example": {"target_field": "margin", "expression": "(revenue - cost) / revenue"},
                         "rules": "target_field must be a number/currency/percent field; no cell references like B2; "
                                  "division by zero gives null"},
            "limits": {"records_per_push": MAX_RECORDS, "fields": 200},
        }
        if view_id:
            try:
                v = store.get_view(view_id)
            except ViewError as e:
                fail(e)
            out["view"] = {k: v[k] for k in ("view_id", "title", "fields", "key_field", "formulas", "version")}
            out["view"]["record_count"] = len(v["records"])
        return out

    @mcp.tool()
    def push_spreadsheet_view(title: str, fields: list[dict], records: list[dict], view_id: str | None = None,
                              formulas: list[dict] | None = None, key_field: str | None = None) -> dict:
        """Create or replace a non-grid spreadsheet view in the app.

        fields: [{key, label, format}] with format one of text, number, currency, percent, date.
        records: objects keyed by field key, with final computed values (evaluate formulas first).
        formulas: optional [{target_field, expression}] using field names, e.g. margin = (revenue - cost) / revenue;
        the app recalculates them whenever values change. view_id: omit to create a new view.
        key_field: optional natural key such as sku for later patches. Returns view_id and a deep link."""
        try:
            view = normalize_view(title, fields, records, formulas, key_field)
            vid, ver = store.put_view(view, view_id)
        except ViewError as e:
            fail(e)
        return {"view_id": vid, "version": ver, "record_count": len(view["records"]), "open": deep_link(vid),
                "note": "Use update_records with id or key for follow-up changes."}

    @mcp.tool()
    def update_records(view_id: str, updates: list[dict], upsert: bool = False) -> dict:
        """Patch records without re-sending the view. updates: [{"key": <key_field value>, "fields": {...}}]
        or [{"id": <_id from get_view>, "fields": {...}}]. Only the given fields change; formulas recalculate.
        upsert=true inserts records whose key doesn't exist yet."""
        try:
            res = store.update_records(view_id, updates, upsert)
        except ViewError as e:
            fail(e)
        return {**res, "view_id": view_id, "open": deep_link(view_id)}

    @mcp.tool()
    def list_views() -> list[dict]:
        """Views in this workspace, newest first."""
        return store.list_views()

    @mcp.tool()
    def get_view(view_id: str, offset: int = 0, limit: int = 100) -> dict:
        """Read a view back: fields, formulas and a page of records (each with its _id)."""
        try:
            v = store.get_view(view_id)
        except ViewError as e:
            fail(e)
        limit = max(1, min(limit, 1000))
        return {**{k: v[k] for k in ("view_id", "title", "fields", "key_field", "formulas", "version")},
                "record_count": len(v["records"]), "records": v["records"][offset:offset + limit]}

    return mcp


# ------------------------------------------------------------------ OAuth 2.1 (authorization code + PKCE, dynamic registration)
def make_provider(store: Store, issuer: str):
    from mcp.server.auth.provider import (AccessToken, AuthorizationCode, AuthorizationParams, RefreshToken,
                                          construct_redirect_uri)
    from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

    class Provider:
        async def get_client(self, client_id: str):
            d = store.oauth_get("client", client_id, hash_key=False)
            return OAuthClientInformationFull.model_validate(d) if d else None

        async def register_client(self, client_info: OAuthClientInformationFull):
            store.oauth_put("client", client_info.client_id, client_info.model_dump(mode="json"), hash_key=False)

        async def authorize(self, client, params: AuthorizationParams) -> str:
            req = secrets.token_urlsafe(24)
            store.oauth_put("pending", req, {"client_id": client.client_id, "client_name": client.client_name or client.client_id,
                                             "redirect_uri": str(params.redirect_uri), "state": params.state,
                                             "code_challenge": params.code_challenge, "scopes": params.scopes or [SCOPE],
                                             "explicit": params.redirect_uri_provided_explicitly,
                                             "resource": params.resource}, ttl=600)
            return f"{issuer}/consent?req={req}"

        async def load_authorization_code(self, client, authorization_code: str):
            d = store.oauth_get("code", authorization_code)
            return AuthorizationCode(**d) if d and d["client_id"] == client.client_id else None

        async def exchange_authorization_code(self, client, authorization_code) -> OAuthToken:
            store.oauth_del("code", authorization_code.code)              # codes are single use
            return self._issue(client.client_id, authorization_code.scopes, authorization_code.resource)

        async def load_refresh_token(self, client, refresh_token: str):
            d = store.oauth_get("refresh", refresh_token)
            return RefreshToken(**d) if d and d["client_id"] == client.client_id else None

        async def exchange_refresh_token(self, client, refresh_token, scopes: list[str]) -> OAuthToken:
            store.oauth_del("refresh", refresh_token.token)               # rotate
            return self._issue(client.client_id, scopes or refresh_token.scopes, None)

        async def load_access_token(self, token: str):
            if token.startswith("dcs_"):                                  # per-workspace API token
                return AccessToken(token=token, client_id="api-token", scopes=[SCOPE]) if store.check_token(token) else None
            d = store.oauth_get("access", token)
            return AccessToken(**d) if d else None

        async def revoke_token(self, token):
            for kind in ("access", "refresh"):
                store.oauth_del(kind, token.token)

        async def exchange_identity_assertion(self, *a, **k):
            raise NotImplementedError

        def _issue(self, client_id, scopes, resource) -> OAuthToken:
            access, refresh, now = secrets.token_urlsafe(32), secrets.token_urlsafe(32), int(time.time())
            store.oauth_put("access", access, {"token": access, "client_id": client_id, "scopes": scopes,
                                               "expires_at": now + 3600, "resource": resource}, ttl=3600)
            store.oauth_put("refresh", refresh, {"token": refresh, "client_id": client_id, "scopes": scopes,
                                                 "expires_at": now + 30 * 86400}, ttl=30 * 86400)
            return OAuthToken(access_token=access, token_type="Bearer", expires_in=3600, refresh_token=refresh,
                              scope=" ".join(scopes))

        def finish(self, req: str, code_typed: str) -> str:
            p = store.oauth_get("pending", req)
            if not p:
                raise ValueError("This approval request expired. Start the connection again from your AI app.")
            if not store.use_pairing_code(code_typed):
                raise ValueError("That code is wrong or expired. Get a new one in DataClean Studio → AI connections.")
            store.oauth_del("pending", req)
            code = secrets.token_urlsafe(32)
            store.oauth_put("code", code, {"code": code, "scopes": p["scopes"], "expires_at": time.time() + 300,
                                           "client_id": p["client_id"], "code_challenge": p["code_challenge"],
                                           "redirect_uri": p["redirect_uri"], "redirect_uri_provided_explicitly": p["explicit"],
                                           "resource": p["resource"]}, ttl=300)
            return construct_redirect_uri(p["redirect_uri"], code=code, state=p["state"])

    return Provider()


CONSENT = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Connect to DataClean Studio</title>
<style>body{{font:16px system-ui;background:#EEF2EF;color:#12201B;display:grid;place-items:center;min-height:100vh;margin:0}}
main{{background:#fff;border:1px solid #C7D3CC;border-left:6px solid #2D6A5A;border-radius:6px;padding:28px;max-width:420px}}
h1{{font-size:1.3rem;margin:0 0 8px}}input{{font:600 1.4rem monospace;letter-spacing:.2em;width:100%;padding:10px;margin:12px 0;box-sizing:border-box}}
button{{background:#2D6A5A;color:#fff;border:0;border-radius:4px;padding:12px 18px;font-weight:600;width:100%}}.err{{color:#B42318}}small{{color:#4E5D56}}</style>
<main><h1>Allow {client} to push views into DataClean Studio?</h1>
<p><small>It will be able to create and update views. After approving you'll return to <b>{host}</b>.</small></p>
{error}<form method=post><input type=hidden name=req value="{req}">
<label>Connection code from DataClean Studio → AI connections<input name=code inputmode=numeric autocomplete=one-time-code required></label>
<button>Approve</button></form></main>"""


def build_http_app(store: Store, port: int, public_url: str | None):
    from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
    from mcp.server.transport_security import TransportSecuritySettings
    from starlette.requests import Request
    from starlette.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse

    issuer = (public_url or f"http://127.0.0.1:{port}").rstrip("/")
    provider = make_provider(store, issuer)
    auth = AuthSettings(issuer_url=issuer, resource_server_url=f"{issuer}/mcp", validate_token_resource=False,
                        client_registration_options=ClientRegistrationOptions(enabled=True, valid_scopes=[SCOPE],
                                                                              default_scopes=[SCOPE]),
                        revocation_options=RevocationOptions(enabled=True), required_scopes=[SCOPE])
    mcp = build_server(store, auth, provider)

    @mcp.custom_route("/consent", methods=["GET", "POST"])
    async def consent(request: Request):
        form = await request.form() if request.method == "POST" else {}
        req = request.query_params.get("req") or form.get("req", "")
        pending = store.oauth_get("pending", req)
        if not pending:
            return HTMLResponse("<p>This approval request expired. Start the connection again from your AI app.</p>", 400)
        err = ""
        if request.method == "POST":
            try:
                return RedirectResponse(provider.finish(req, str(form.get("code", ""))), status_code=302)
            except ValueError as e:
                err = f"<p class=err>{html.escape(str(e))}</p>"
        return HTMLResponse(CONSENT.format(client=html.escape(pending["client_name"]), host=html.escape(urlparse(pending["redirect_uri"]).netloc),
                                           req=html.escape(req), error=err))

    @mcp.custom_route("/events", methods=["GET"])
    async def events(request: Request):
        """Server-Sent Events: view changes, for UIs other than the built-in one. Needs the same bearer token."""
        tok = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        if not tok or not await provider.load_access_token(tok):
            return JSONResponse({"error": "invalid_token"}, status_code=401)
        want = request.query_params.get("view_id")
        last = store.last_event()

        async def stream():
            nonlocal last
            yield ": connected\n\n"
            while not await request.is_disconnected():
                for e in store.events_since(last):
                    last = e["seq"]
                    if not want or e["view_id"] == want:
                        yield f"event: view\ndata: {json.dumps(e)}\n\n"
                await asyncio.sleep(1)
        return StreamingResponse(stream(), media_type="text/event-stream")

    hosts = ["127.0.0.1", "127.0.0.1:*", "localhost", "localhost:*"]
    if public_url:
        h = urlparse(public_url).netloc
        hosts += [h, f"{h}:*"]
    security = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts,
                                         allowed_origins=[f"http://{x}" for x in hosts] + ([public_url.rstrip("/")] if public_url else []))
    return mcp.streamable_http_app(transport_security=security, host="127.0.0.1"), issuer


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("stdio")
    h = sub.add_parser("http")
    h.add_argument("--port", type=int, default=8765)
    h.add_argument("--public-url", help="https URL of your tunnel, for remote clients (OAuth)")
    t = sub.add_parser("token")
    t.add_argument("name")
    a = ap.parse_args()
    store = Store()
    if a.mode == "stdio":
        build_server(store).run("stdio")
    elif a.mode == "token":
        print(store.create_token(a.name))
    else:
        import uvicorn
        app, issuer = build_http_app(store, a.port, a.public_url)
        print(f"DataClean Studio MCP endpoint: {issuer}/mcp  (listening on 127.0.0.1:{a.port} only)", file=sys.stderr)
        uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
