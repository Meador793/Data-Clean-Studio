# Project context: DataClean Studio

> **For AI assistants starting a new chat:** read this file first, then `README.md`. Follow the **Rules for changes** section.
> **For the owner:** update *Current status* at the end of every coding session (or ask the AI to do it).

_Last updated: 2026-12-21 (afternoon)_

## What this is
A local data-cleaning app, similar to Power Query. It cleans files and SQL database/warehouse tables, recommends fixes based on the 10 role guides in `guides/`, and can use local GGUF models through llama.cpp. Raw data is never modified. Steps are reversible. Bad rows are quarantined, never dropped.

## Tech stack
- **Language:** Python 3.11+ (installers ship Python 3.12 via `uv`)
- **UI:** Streamlit (`app.py`), Altair charts
- **Data:** pandas 2.x/3.x, pyarrow, openpyxl, rapidfuzz, scipy
- **Databases:** SQLAlchemy 2.x. Drivers are optional (`requirements-db.txt`). The SQL compiler targets PostgreSQL, Redshift, MySQL, SQL Server, Snowflake, BigQuery, Databricks, DuckDB, SQLite and Oracle.
- **Local AI:** llama-cpp-python (optional, `requirements-ai.txt`), GGUF models in `models/`
- **Tests:** pytest, plus Streamlit `AppTest` for end-to-end UI flows
- **CI/CD:** GitHub Actions. `tests.yml` runs on Windows, macOS and Linux. `release.yml` publishes a free public Release on every app change (stable asset names). `pages.yml` publishes `site/` to GitHub Pages.

## Folder structure
| Path | What lives there |
|---|---|
| `desktop.py` | Desktop launcher: starts the engine (HTTPS, localhost only) and opens a native window (pywebview), stopping the engine when the window closes |
| `app.py` | All UI. The tabs are Load, Profile, Clean (Applied Steps), AI, SQL, Compare, Export and Guides. |
| `core/steps.py` | The 45 cleaning operations (`@op` registry) and `run_pipeline`. This is the heart of the app. |
| `core/profile.py` | Column profiling and the sentinel, fuzzy-label and PII detectors |
| `core/recommend.py` | Rule-based recommendations, driven by the role (`DOMAINS`) and the analysis type |
| `core/sources.py` | File readers, DB connect/list/read, safe write-back, read-only query guard |
| `core/sqlgen.py` | Compiles the steps into dialect SQL (`COMPILERS`, the `D` dialect helper) |
| `core/llm.py` | GGUF loading, the AI normalizer, plan suggestions and chat |
| `core/secure.py` | Encryption: TLS for databases, verifying the session is encrypted, a localhost HTTPS certificate, AES-256-GCM for downloads |
| `core/skins.py` | Skins (Streamlit theme + CSS) and the pipeline header strip |
| `core/drift.py`, `core/report.py`, `core/guides.py` | Drift (PSI/KS), Excel and Markdown reports, guide search |
| `mcp_server.py` | MCP server: semantic tools (`push_spreadsheet_view`, `update_records`, `get_view_schema`, `list_views`, `get_view`), stdio and Streamable HTTP, OAuth 2.1 (pairing-code consent) and `dcs_` API tokens, SSE `/events` |
| `core/views.py` | View store for MCP pushes: strict validation with fixable errors, safe formula evaluator, encrypted SQLite storage, tokens, OAuth records, pairing codes |
| `core/pipeline.py` | dbt-style pipelines: `dataclean_project.yml` (sources → models with recipes → targets), DAG order, `+name`/`name+` selectors, data tests, `run_results.json`, scheduler files (cron, Windows, Airflow, Dagster, Prefect, GitHub Actions) |
| `pipeline.py` | Pipeline CLI: `init`, `ls`, `run`, `test`, `build`, `schedule` (exit 0 ok / 1 failed / 2 bad project) |
| `run_recipe.py` | Command-line re-run of a saved recipe |
| `guides/` | The 10 data-cleaning guides (content, not code) |
| `installers/` | `build.py` (makes the zips), Windows `.bat` launchers and `.nsi` NSIS installer script, macOS `.command` launchers |
| `tests/` | `test_core.py` (engine, SQL equivalence, security guards, AI routing), `test_app.py` (UI flows), `test_security.py`, `test_desktop.py`, `test_mcp.py` (MCP tools, validation, formulas, OAuth), `test_pipeline.py` (DAG, selectors, tests, exit codes, scheduler files) |
| `samples/` | `messy_customers.csv`. The demo SQLite DB is generated from it at runtime. |
| `docs/` | Screenshots and the original setup notes |
| `site/` | The public website (GitHub Pages): 3D hero (Three.js, vendored), free download links |

## How to run and test
```bash
pip install -r requirements.txt pytest
streamlit run app.py          # the app
python -m pytest -q           # ALL tests; run after every change
python installers/build.py    # build the installer zips into dist/
```

## Rules for changes (read before editing)
1. **Run `python -m pytest -q` after every change.** If a test fails, fix it before moving on. Paste failures back into the chat.
2. **Never break these guarantees.** Each has a test.
   - Raw data is never modified.
   - The write-back target can never be the source table.
   - Custom SQL stays read-only.
   - In-database SQL produces the same result as the in-app pandas result.
   - Rows are quarantined, never silently dropped.
   - AI output is constrained and reviewed before it is applied.
   - Database connections require TLS by default and refuse unencrypted sessions.
   - Downloads can be encrypted; uploaded database files never touch disk.
   - The MCP HTTP server listens on 127.0.0.1 only and rejects calls without a valid OAuth or `dcs_` token. Views, tokens and OAuth records are encrypted or hashed at rest. Formulas never run `eval`.
3. **Adding an operation:** add an `@op` in `core/steps.py`. If it has a SQL equivalent, add `c_<key>` in `core/sqlgen.py` and set `sql="<key>"`. Add a test.
4. **Adding a recommendation:** add it in `core/recommend.py` and cite the guide file it comes from.
5. **New features need a test.** Use `tests/test_core.py` for logic and `tests/test_app.py` for UI flows.

## Current status
**Done (v0.1):**
- File and database loading (10 dialects)
- Profiling and guide-based recommendations
- 45 operations, Applied Steps, undo, recipes
- Quarantine and the 1% row-loss warning
- SQL compiler with in-database run and reject tables (SQLite and DuckDB results verified to match pandas)
- Safe write-back with an audit table
- AI normalizer, AI plan and AI chat (tested with a stub model)
- Drift, exports (CSV/XLSX/Parquet/JSON/log/recipe), guide search
- Installers: Windows setup.exe, Windows portable zip, macOS Apple Silicon and Intel zips (built by CI)
- Health check on load: missing values (including disguised ones) and outliers
- Encryption in transit (DB TLS enforced and verified, HTTPS for the app) and at rest (encrypted downloads, in-memory uploads)
- 5 skins, plus a pipeline header strip
- Runs as desktop software in its own window (no browser, no certificate warning)
- MCP server (v0.4): Claude Desktop/Code, Copilot in VS Code and Gemini CLI over stdio; Claude.ai, ChatGPT and Copilot Studio over HTTPS tunnel with OAuth 2.1 + PKCE; live-refreshing "AI connections" tab with deep links
- Pipelines (v0.5): recipes as models in a DAG with data tests, CLI with exit codes, scheduler integrations, "Automate it" in the Export tab
- 62 automated tests in CI on 3 operating systems, plus a real PostgreSQL job

**Not yet verified:**
- A real GGUF model run
- The generated SQL against live SQL Server, Snowflake, BigQuery, Databricks, Redshift, MySQL or Oracle
- The installers on real Windows and macOS hardware

**Ideas for next:**
- Multiple imputation (MICE) and KNN imputation
- Entity resolution beyond fuzzy label grouping
- Signed and notarized macOS app, and a signed Windows installer (removes the security warnings)
- Saved database connections (in the OS keychain)
- In-database SQL execution for pipeline models (currently pandas)

## Working setup
- **Coding environment:** Claude, with this repo connected. Start a new chat with: *"Read PROJECT_CONTEXT.md in Meador793/Data-Clean-Studio and continue from Current status."*
- **Language / framework:** Python + Streamlit
