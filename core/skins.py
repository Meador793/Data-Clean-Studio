"""App skins: each sets Streamlit's own theme (so grids, widgets and charts follow) plus a little CSS."""
from __future__ import annotations

SKINS = {
    "Verdigris": dict(base="light", primary="#2D6A5A", bg="#F4F7F5", panel="#E3EBE6", text="#18231E", muted="#5B6B63",
                      border="#C9D6CE", sidebar="#EAF0EC", font="sans-serif", chart="#2D6A5A", pattern="none",
                      blurb="Cool grey-green workbench"),
    "Blueprint": dict(base="dark", primary="#2F8FD6", bg="#0B1C2E", panel="#12283F", text="#DCE9F5", muted="#8FA9C2",
                      border="#24425F", sidebar="#0F2236", font="sans-serif", chart="#5DB3F0",
                      pattern="linear-gradient(rgba(120,170,220,.07) 1px, transparent 1px) 0 0/24px 24px, "
                              "linear-gradient(90deg, rgba(120,170,220,.07) 1px, transparent 1px) 0 0/24px 24px",
                      blurb="Navy drafting grid"),
    "Ledger": dict(base="light", primary="#A3201B", bg="#F6F6F1", panel="#ECECE3", text="#1F2328", muted="#5E6670",
                   border="#D3D3C7", sidebar="#EFEFE7", font="serif", chart="#A3201B",
                   pattern="repeating-linear-gradient(#F6F6F1 0 27px, rgba(70,110,170,.13) 27px 28px)",
                   blurb="Ruled accounting paper, red ink"),
    "Terminal": dict(base="dark", primary="#C77C02", bg="#0C0A06", panel="#1A150C", text="#F2D9A6", muted="#B49A6B",
                     border="#3A2E17", sidebar="#120F08", font="monospace", chart="#E59A1C", pattern="none",
                     blurb="Amber phosphor, monospace"),
    "High contrast": dict(base="light", primary="#0040A8", bg="#FFFFFF", panel="#EDEFF3", text="#000000", muted="#30343B",
                          border="#5A606B", sidebar="#F4F5F7", font="sans-serif", chart="#0040A8", pattern="none",
                          blurb="Maximum legibility"),
}
DEFAULT = "Verdigris"


def theme_options(name: str) -> dict:
    k = SKINS.get(name, SKINS[DEFAULT])
    return {"theme.base": k["base"], "theme.primaryColor": k["primary"], "theme.backgroundColor": k["bg"],
            "theme.secondaryBackgroundColor": k["panel"], "theme.textColor": k["text"], "theme.borderColor": k["border"],
            "theme.font": k["font"], "theme.sidebar.backgroundColor": k["sidebar"]}


def apply(st, name: str) -> bool:
    """Set the theme; returns True when something changed (caller reruns so the browser picks it up)."""
    changed = False
    for opt, val in theme_options(name).items():
        try:
            if st._config.get_option(opt) != val:
                st._config.set_option(opt, val)
                changed = True
        except Exception:      # an option this Streamlit version doesn't know: skip, CSS still applies
            continue
    return changed


def css(name: str) -> str:
    k = SKINS.get(name, SKINS[DEFAULT])
    return f"""<style>
:root {{--dcs-accent:{k['primary']}; --dcs-text:{k['text']}; --dcs-muted:{k['muted']}; --dcs-panel:{k['panel']};
        --dcs-border:{k['border']}; --dcs-bg:{k['bg']};}}
.stApp {{background: {k['pattern'] if k['pattern'] != 'none' else k['bg']}, {k['bg']};}}
.block-container {{padding-top: 3.4rem; max-width: 1500px;}}
.dcs-hero {{display:flex; align-items:center; justify-content:space-between; gap:24px; flex-wrap:wrap;
           padding:14px 20px; margin:0 0 14px; border:1px solid var(--dcs-border); border-left:6px solid var(--dcs-accent);
           border-radius:6px; background:var(--dcs-panel);}}
.dcs-mark {{font-size:1.55rem; font-weight:700; letter-spacing:-.02em; color:var(--dcs-text);}}
.dcs-mark small {{display:block; font-size:.8rem; font-weight:400; letter-spacing:0; color:var(--dcs-muted);}}
.dcs-flow {{display:flex; align-items:center; gap:10px; flex-wrap:wrap; color:var(--dcs-muted); font-size:.9rem;}}
.dcs-flow b {{display:block; font-size:1.35rem; line-height:1.1; color:var(--dcs-text); font-variant-numeric:tabular-nums;}}
.dcs-flow .node {{padding:4px 12px; border-radius:4px; background:var(--dcs-bg); border:1px solid var(--dcs-border);}}
.dcs-flow .node.out b {{color:var(--dcs-accent);}}
.dcs-flow .arrow {{color:var(--dcs-accent); font-weight:700;}}
[data-testid="stMetric"] {{background:var(--dcs-panel); border:1px solid var(--dcs-border); border-radius:6px; padding:10px 14px;}}
[data-testid="stTabs"] button[role="tab"] p {{font-weight:600;}}
.step-row {{border-left:3px solid var(--dcs-accent); padding:2px 0 2px 10px; margin:2px 0;}}
.step-off {{border-left-color:var(--dcs-border); opacity:.6;}}
.step-sel {{background:var(--dcs-panel);}}
.muted {{color:var(--dcs-muted); font-size:.9rem;}}
@media (prefers-reduced-motion: no-preference) {{ .dcs-flow .node.out b {{transition: color .3s;}} }}
</style>"""


def hero(raw_rows: int | None, steps: int, clean_rows: int | None, quarantined: int, name: str | None) -> str:
    if raw_rows is None:
        flow = "<span>Load a file or a database table to start</span>"
    else:
        flow = (f"<div class='node'><b>{raw_rows:,}</b>raw rows</div><span class='arrow'>→</span>"
                f"<div class='node'><b>{steps}</b>applied steps</div><span class='arrow'>→</span>"
                f"<div class='node out'><b>{clean_rows:,}</b>clean rows</div>"
                f"<div class='node'><b>{quarantined:,}</b>quarantined</div>")
    sub = f"Working on <b>{_esc(name)}</b>" if name else "Clean data with rules from your guides"
    return (f"<div class='dcs-hero'><div class='dcs-mark'>DataClean Studio<small>{sub}</small></div>"
            f"<div class='dcs-flow'>{flow}</div></div>")


def _esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
