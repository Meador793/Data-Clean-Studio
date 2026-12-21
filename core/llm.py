"""Local GGUF models (llama.cpp) for AI-assisted cleaning.

Patterns from the guides' "AI-assisted cleaning" chapter:
- Clean DISTINCT values, not rows, and cache the mapping.
- Constrained outputs: JSON with an allowed list + UNKNOWN + confidence.
- Confidence routing: >=0.9 auto, 0.6-0.9 review, <0.6 leave raw.
- The model proposes rules/steps; a human approves; the app applies them deterministically.
- PII columns are excluded from prompts unless the user allows them. Nothing leaves this machine.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .steps import OPS, Step, _text, new_step

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
INSTALL_HINT = ("pip install llama-cpp-python   (CPU wheel without a compiler: pip install llama-cpp-python "
                "--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu)")
SYSTEM = ("You are a careful data-cleaning assistant running locally. Follow the operating rules: raw data is immutable, "
          "never invent values, flag before you fill, quarantine instead of silently dropping, and say when a decision "
          "needs a human. Be concise and specific to the columns you are given.")


class LLMError(Exception):
    pass


def list_models(extra_dirs: list[str] | None = None) -> list[Path]:
    found = []
    for d in [MODELS_DIR] + [Path(x) for x in (extra_dirs or []) if x]:
        if d.is_dir():
            found += sorted(d.glob("*.gguf"))
    return found


def save_upload(name: str, chunks) -> Path:
    """Stream an uploaded file into models/ (chunks: iterable of bytes)."""
    MODELS_DIR.mkdir(exist_ok=True)
    safe = re.sub(r"[^\w.\- ]", "_", Path(name).name)
    if not safe.lower().endswith(".gguf"):
        raise LLMError("Only .gguf model files are supported")
    dest = MODELS_DIR / safe
    with open(dest, "wb") as f:
        for ch in chunks:
            f.write(ch)
    with open(dest, "rb") as f:
        if f.read(4) != b"GGUF":
            dest.unlink(missing_ok=True)
            raise LLMError("This file is not a GGUF model (missing GGUF header)")
    return dest


class LocalLLM:
    def __init__(self, path: str, n_ctx: int = 4096, n_gpu_layers: int = 0, n_threads: int | None = None):
        try:
            from llama_cpp import Llama
        except ImportError:
            raise LLMError(f"llama-cpp-python is not installed. {INSTALL_HINT}")
        p = Path(path)
        if not p.exists():
            raise LLMError(f"Model not found: {path}")
        try:
            self.llm = Llama(model_path=str(p), n_ctx=n_ctx, n_gpu_layers=n_gpu_layers, n_threads=n_threads,
                             verbose=False)
        except Exception as e:
            raise LLMError(f"Could not load model: {e}")
        self.name = p.name
        self.n_ctx = n_ctx

    def chat(self, messages: list[dict], max_tokens: int = 800, temperature: float = 0.1, json_mode: bool = False) -> str:
        kw = {"response_format": {"type": "json_object"}} if json_mode else {}
        try:
            out = self.llm.create_chat_completion(messages=messages, max_tokens=max_tokens, temperature=temperature, **kw)
        except Exception as e:
            raise LLMError(f"Generation failed: {e}")
        return out["choices"][0]["message"]["content"] or ""


def parse_json(text: str):
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", text, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    raise LLMError("The model did not return valid JSON. Try again, lower the temperature, or use a larger model.")


# ------------------------------------------------------------------ context building
def dataset_context(df: pd.DataFrame, prof: pd.DataFrame, blocked: set[str], include_examples: bool = True,
                    max_cols: int = 60) -> str:
    lines = [f"Rows: {len(df):,}. Columns: {df.shape[1]}."]
    for r in prof.head(max_cols).to_dict("records"):
        c = r["column"]
        line = f"- {c} | {r['dtype']} | role {r.get('role')} | null {r['null_pct']}% | unique {r['n_unique']}"
        if c in blocked:
            line += " | values hidden (possible PII)"
        elif include_examples and r.get("top_values"):
            line += f" | top: {str(r['top_values'])[:160]}"
        lines.append(line)
    return "\n".join(lines)


def op_catalog() -> str:
    rows = []
    for o in OPS.values():
        if o.key in ("merge_queries", "append_queries"):
            continue
        params = ", ".join(f"{p.name}:{p.kind}" + (f"[{'|'.join(map(str, p.options))}]" if p.options else "")
                           for p in o.params)
        rows.append(f"{o.key}({params}) — {o.help}")
    return "\n".join(rows)


# ------------------------------------------------------------------ tasks
def suggest_plan(llm: LocalLLM, context: str, guidance: str, domain: str, analysis: str,
                 df: pd.DataFrame) -> list[tuple[Step, str, str]]:
    prompt = (f"Role: {domain}. Analysis type: {analysis}.\n\nGUIDE EXCERPTS:\n{guidance}\n\nDATASET PROFILE:\n{context}\n\n"
              f"AVAILABLE OPERATIONS (use only these keys and parameter names):\n{op_catalog()}\n\n"
              "Propose an ordered cleaning plan (at most 12 steps): structure, disguised nulls, types, categories, "
              "duplicates, outliers (flag), missing values. Use exact column names from the profile. Respond as JSON: "
              '{"steps": [{"op": "<key>", "params": {...}, "why": "<one sentence>"}]}')
    data = parse_json(llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                               max_tokens=1500, json_mode=True))
    items = data.get("steps", data) if isinstance(data, dict) else data
    out = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        key, why = it.get("op"), str(it.get("why", ""))
        if key not in OPS:
            out.append((None, why, f"Unknown operation '{key}' — skipped"))
            continue
        allowed = {p.name: p for p in OPS[key].params}
        params = {k: v for k, v in (it.get("params") or {}).items() if k in allowed}
        issue = ""
        for name, prm in allowed.items():
            if prm.kind in ("column", "columns") and name in params:
                vals = params[name] if isinstance(params[name], list) else [params[name]]
                bad = [v for v in vals if v not in df.columns]
                if bad:
                    issue = f"Unknown column(s) {bad} — check before adding"
                if prm.kind == "column" and isinstance(params[name], list):
                    params[name] = params[name][0] if params[name] else None
                if prm.kind == "columns" and not isinstance(params[name], list):
                    params[name] = [params[name]]
            if prm.kind == "choice" and name in params and params[name] not in prm.options:
                params.pop(name)
        out.append((new_step(key, params, None, note=f"AI: {why}"), why, issue))
    return out


def normalize_values(llm: LocalLLM, values: list[str], canonical: list[str], column: str, cache: dict,
                     batch: int = 40) -> pd.DataFrame:
    """Map distinct raw values to a canonical list (or to the best existing spelling) with confidence routing."""
    allowed = canonical or values
    allowed_set = set(allowed) | {"UNKNOWN"}
    rows, todo = [], []
    for v in values:
        key = (llm.name, column, v, tuple(sorted(canonical)))
        if key in cache:
            rows.append(cache[key])
        else:
            todo.append(v)
    for i in range(0, len(todo), batch):
        chunk = todo[i:i + batch]
        prompt = (f"Map raw values of the column '{column}' to a canonical list.\n"
                  f"Allowed outputs: {json.dumps(allowed[:300], ensure_ascii=False)} or \"UNKNOWN\".\n"
                  "Rules: never invent a new category; fix spelling, case, abbreviations and synonyms only; if two outputs "
                  "are plausible return \"UNKNOWN\". Confidence is 0-1.\n"
                  'Return JSON: {"mappings": [{"raw": str, "clean": str, "confidence": float, "reason": str}]}\n'
                  f"Raw values: {json.dumps(chunk, ensure_ascii=False)}")
        data = parse_json(llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                                   max_tokens=min(3000, 60 * len(chunk) + 200), json_mode=True))
        got = {str(m.get("raw")): m for m in (data.get("mappings", []) if isinstance(data, dict) else data)
               if isinstance(m, dict)}
        for v in chunk:
            m = got.get(v, {})
            clean = str(m.get("clean", "UNKNOWN"))
            try:
                conf = max(0.0, min(1.0, float(m.get("confidence", 0))))
            except (TypeError, ValueError):
                conf = 0.0
            reason = str(m.get("reason", ""))[:200]
            if clean not in allowed_set:          # constrained output: reject invented categories
                reason = f"rejected '{clean}' (not in allowed list). " + reason
                clean, conf = "UNKNOWN", 0.0
            row = {"raw": v, "clean": clean, "confidence": round(conf, 2), "reason": reason}
            cache[(llm.name, column, v, tuple(sorted(canonical)))] = row
            rows.append(row)
    out = pd.DataFrame(rows, columns=["raw", "clean", "confidence", "reason"])
    out["route"] = out["confidence"].map(lambda c: "auto" if c >= .9 else "review" if c >= .6 else "leave raw")
    out["accept"] = (out["route"] == "auto") & (out["clean"] != "UNKNOWN") & (out["clean"] != out["raw"])
    return out


def ask(llm: LocalLLM, question: str, context: str, guidance: str, history: list[dict]) -> str:
    msgs = [{"role": "system", "content": SYSTEM + "\n\nGUIDE EXCERPTS:\n" + guidance + "\n\nDATASET:\n" + context}]
    msgs += history[-6:]
    msgs.append({"role": "user", "content": question})
    return llm.chat(msgs, max_tokens=900, temperature=0.2)


def distinct_values(s: pd.Series, limit: int = 500) -> list[str]:
    return [v for v in _text(s).dropna().str.strip().value_counts().head(limit).index if v != ""]
