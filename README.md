# DataClean Studio

A local data-cleaning workbench that works like Power Query and Excel's cleanup tools. It loads files or tables from any SQL database or warehouse, recommends fixes using the bundled **Data Cleaning Guides for AI**, and cleans data in the app or **inside the database** with generated SQL. Local GGUF models (llama.cpp) can help, and nothing leaves your computer.

Raw data is never modified. Every change is a reversible step in an **Applied Steps** list. Bad rows are quarantined with a reason code instead of being silently dropped.

---

## Download and install

Free. Download from the **[website](https://meador793.github.io/Data-Clean-Studio/)** or the **[latest release](https://github.com/Meador793/Data-Clean-Studio/releases/latest)**. You don't need Python: the first start downloads it into the app folder (a few minutes, needs internet).

| Your computer | Download | Then |
|---|---|---|
| **Windows** | [DataCleanStudio-windows-setup.exe](https://github.com/Meador793/Data-Clean-Studio/releases/latest/download/DataCleanStudio-windows-setup.exe) | Run it. No admin rights needed. If SmartScreen warns, click *More info → Run anyway*. Start it from the Start menu or the desktop. |
| Windows (no install) | [DataCleanStudio-windows-portable.zip](https://github.com/Meador793/Data-Clean-Studio/releases/latest/download/DataCleanStudio-windows-portable.zip) | Unzip anywhere and double-click **Start DataClean Studio.bat**. |
| **Mac with M1/M2/M3/M4** | [DataCleanStudio-macos-apple-silicon.zip](https://github.com/Meador793/Data-Clean-Studio/releases/latest/download/DataCleanStudio-macos-apple-silicon.zip) | Unzip, then **right-click → Open** on **Start DataClean Studio.command** (first time only; the app isn't notarized). |
| **Intel Mac** | [DataCleanStudio-macos-intel.zip](https://github.com/Meador793/Data-Clean-Studio/releases/latest/download/DataCleanStudio-macos-intel.zip) | Same as above. |

Not sure which Mac you have? Apple menu → *About This Mac*. "Chip: Apple M…" means Apple Silicon; "Processor: Intel" means Intel.

It opens in **its own app window**, like any desktop program, not in your browser. Each package also has **Install AI support** (local GGUF models) and **Install database drivers** launchers. Run them after the first start if you need those features.

**From source (developers):** `pip install -r requirements.txt` and then `python desktop.py` (app window), or `streamlit run app.py` (browser). Or use `run_windows.bat` / `./run_mac_linux.sh`.

## Screenshots

**Recommendations from the guides.** Each one shows why the data is messy, the guide rule it comes from, and a one-click fix.

![Profile and recommendations](docs/screenshots/profile.jpg)

**Applied Steps, Power Query style.** Preview any step, reorder, turn steps on or off, undo.

![Applied steps](docs/screenshots/applied-steps.jpg)

**Clean inside the database.** The steps compile to SQL for your database and create a new table, plus reject tables.

![SQL database](docs/screenshots/sql-database.jpg)

**Local AI with GGUF models.** Runs on your computer; nothing is sent anywhere.

![AI assistant](docs/screenshots/ai-assistant.jpg)

---

## What it does

| Tab | What you do there |
|---|---|
| **Load data** | A **health check runs automatically on every load**: missing values (including disguised ones like 'N/A', -999 and 1900-01-01) and outliers (Tukey fences and robust z-score) per column, with one-click fixes. Load CSV/TSV/TXT, Excel (every sheet), JSON/JSONL, Parquet or Feather files. Or connect to PostgreSQL, MySQL/MariaDB, SQL Server/Azure SQL/Fabric, Oracle, Redshift, Snowflake, BigQuery, Databricks, DuckDB or SQLite, then browse schemas, load a table or view (with a row limit), or run a read-only SELECT. |
| **Profile & recommendations** | See a quality score, column roles, missing values and distributions. Recommendations come from the guides, with *why it's messy*, the guide file each rule comes from, and a ready-made step. **Apply safe fixes** adds only fixes that don't remove, impute or merge values: headers, whitespace, invisible characters, encoding, null tokens and blank rows. |
| **Clean (Applied Steps)** | The Power Query editor: 45 operations in groups (Columns, Text, Types, Missing values, Rows, Outliers, Mapping, Reshape, Dates, Privacy). You can preview at any step, insert after it, turn steps on or off, reorder, delete or undo. The pane also shows column quality and quarantined rows. You can save or load a recipe. |
| **AI assistant** | Load any GGUF model. **Normalize categories** maps distinct values with confidence routing (≥0.9 auto, 0.6–0.9 review, below 0.6 left raw). Outputs are limited to your canonical list, and fuzzy grouping works without AI. **Suggest a cleaning plan** proposes steps that you approve one by one. **Ask about this data** answers questions using the guides and the profile. Columns that look like PII are excluded unless you allow them. |
| **SQL database** | **Clean inside the database**: the steps compile into a CTE chain for your dialect and create a new `<table>_clean` table or view, plus `<table>_clean_rejects_stepN` quarantine tables. You can preview 200 rows, download the `.sql`, or run it after confirming you reviewed it. **Write cleaned data** runs every step in the app and loads the result into a new table in one transaction, with a `_quarantine` table and an `_cleaning_audit` row. |
| **Compare & drift** | Compare two datasets (last month vs this month, train vs production, raw vs clean). Shows PSI by reference quantiles, KS p-values, null-rate change, unseen categories and schema drift. |
| **Export & report** | Clean data as CSV, Excel (data, log, quarantine, profiles and recipe sheets), Parquet or JSON. Also the quarantine CSV, the cleaning log (Markdown, following the guides' template), before/after profiles, and the recipe. |
| **Guides** | Search and read all 10 bundled role guides. |

### How the guides shape the cleaning
Choose the **Role** and **Analysis type** in the sidebar. Recommendations follow the guide for that role:

- **Missing values** follow the master decision tree. Dashboards get an explicit "Unknown" bucket and no imputed measures. Tree models get an indicator column. Linear, NN or KNN models get median plus an indicator. Inferential statistics point to multiple imputation. Time series get interpolation with a gap limit.
- **Accountant, Advisor, Biostatistician, Governance and Warehouse roles:** values are never imputed, duplicates are flagged as exceptions, and outliers are flagged only.
- **Quant role:** extreme values are flagged, never capped. Fat tails are real.
- **Ecommerce role:** negative quantities are treated as legitimate returns, and zero sales are noted as possible censored demand.

The guides' operating rules are built in:
- Raw data is immutable.
- Rows are quarantined, not dropped.
- You flag before you fill: indicator columns come first.
- Learned values (medians, outlier bounds) are fitted once and stored in the recipe.
- Any step that removes more than 1% of rows raises a warning.
- Escalation items are marked **needs a human**.

---

## Encryption and data protection

**In transit**
- **Databases:** TLS is required by default for PostgreSQL, MySQL/MariaDB, SQL Server, Oracle and Redshift, and the server certificate is verified. After connecting, the app asks the database whether the session is really encrypted, and disconnects if not. The Load tab shows the result, e.g. `🔒 Encrypted (TLS): TLSv1.3 TLS_AES_256_GCM_SHA384`.
  - URLs that turn TLS off (`sslmode=disable`, `Encrypt=no`, `insecure_mode=true` …) are refused.
  - For a private CA such as Amazon RDS, give the CA file. For a self-signed server, untick *Verify server certificate*; traffic stays encrypted.
  - Snowflake, BigQuery and Databricks are HTTPS-only.
- **App window ↔ app engine:** DataClean Studio runs as desktop software in its own window (Edge WebView2 on Windows, WebKit on macOS). The window talks to the app's engine over **HTTPS** on this computer only (`localhost`), using a certificate generated on your machine that only the app window trusts. There's no browser and no certificate warning. When you close the window, the engine stops. (`python desktop.py`; without a GUI toolkit it falls back to your browser.)

**At rest**
- **Encrypt downloads** (sidebar): every exported file is encrypted with AES-256-GCM, using a key derived from your passphrase with scrypt. The passphrase is kept in memory only. To decrypt: `python -m core.secure decrypt file.csv.enc file.csv`.
- **Uploaded database files** are opened in memory and never written to disk.
- Datasets, steps and AI chats live in memory for the session. Nothing is cached to disk.
- Data you write back to a database is protected by that database's own encryption at rest (e.g. TDE).

## Skins

Pick a skin in the sidebar. It restyles everything, including grids and charts, and is remembered:

| Skin | Look |
|---|---|
| **Verdigris** (default) | Cool grey-green |
| **Blueprint** | Navy drafting grid |
| **Ledger** | Ruled accounting paper, red ink |
| **Terminal** | Amber phosphor, monospace |
| **High contrast** | Maximum legibility |

## Cleaning SQL databases safely

- **The source table is never written to.** The app refuses a write-back target that matches the source.
- **Custom queries** must be one SELECT or WITH statement. Statements with write keywords are rejected. Connecting with a **read-only database user** is still the best protection.
- **Passwords** go to the database driver only. They are hidden in the UI and scrubbed from error messages, and never saved.
- **In-database SQL** uses each engine's safe casts: `TRY_CAST`, `SAFE_CAST`, `TRY_TO_DATE`, `TO_NUMBER … DEFAULT NULL ON CONVERSION ERROR`, or regex guards where no safe cast exists. Values that fail go to reject tables with a reason code.
- **Steps with no SQL equivalent** are reported, not approximated. These include split column, custom formulas, fuzzy matching, pivot/unpivot, merges, fill down and fixing text encoding. Use **Write cleaned data** for those.
- **Row limits:** profiling and fitted values use the rows you loaded. In-database SQL runs on the **full** table.

Tested: the SQL generated for SQLite and DuckDB was executed and gives the same rows, columns and quarantine counts as the in-app result. The SQL for all 10 dialects is syntax-checked. Before production use, run the **Preview** on your own warehouse.

| Engine | Notes |
|---|---|
| SQL Server | `SELECT … INTO`. Date formats via `TRY_CONVERT` styles (101, 103, 23, 112, 104, 105). No regex or Title case. |
| SQLite | No regex, SHA-256 or Title case. Inner whitespace is not collapsed. |
| MySQL | 8.0+ (CTEs, `REGEXP_REPLACE`). |
| Oracle | 12.2+ (`DEFAULT NULL ON CONVERSION ERROR`). |
| Snowflake / Oracle | Lower-case column names are left unquoted so they match case-insensitive identifiers. |

---

## Pipelines: automate cleaning like dbt

Saved recipes become **models** in a pipeline project. Each model reads a source (file or database table/query) or another model's output, runs its recipe, saves the result and checks **data tests**. Models run in dependency order (a DAG), so a model that fails stops only the models downstream of it.

```yaml
# dataclean_project.yml
name: crm
sources:
  raw_customers: {file: data/customers.csv}
  warehouse:     {url: "${WAREHOUSE_URL}", table: orders, schema: sales}   # passwords stay in env vars
models:
  customers_clean:
    from: raw_customers
    recipe: recipes/customers_clean.json         # Export & report → Recipe (.json)
    target: {file: out/customers_clean.parquet}
    tests:
      - not_null: email
      - unique: customer_id
      - accepted_values: {column: country, values: [US, CA]}
      - range: {column: age, min: 0, max: 120}
      - max_quarantine_pct: 5
  orders_enriched:
    from: warehouse
    recipe: recipes/orders.json                  # a Merge step can join `customers_clean`
    depends_on: [customers_clean]
    target: {url: "${WAREHOUSE_URL}", table: orders_clean, schema: sales, if_exists: replace}
```

```bash
python pipeline.py init my_project              # starter project
python pipeline.py build --project my_project   # run + test everything
python pipeline.py run   --select +orders_enriched   # a model and everything upstream (dbt selector syntax)
python pipeline.py test                         # re-check saved outputs
python pipeline.py schedule airflow --cron "0 6 * * *"   # also: cron, windows, dagster, prefect, github
```

- **Exit codes:** 0 means success, 1 means a model or test failed, 2 means the project file is invalid. Every run writes `target/run_results.json`, so any scheduler can alert on failures.
- **From the app:** open **Export & report → Automate it**. It saves the current recipe as a model, picks tests, runs the pipeline and shows a ready-made scheduler file.
- **Database targets** use the same safe write-back as the SQL tab: one transaction, a quarantine table and an audit row, and TLS is required.

## Connect Claude, ChatGPT, Copilot and Gemini (MCP)

DataClean Studio runs a small MCP server, so an AI assistant can push clean, typed tables (**views**) straight into the app. It doesn't edit cells one by one. The tools are:

| Tool | What it does |
|---|---|
| `get_view_schema` | Formats, limits and formula rules, plus an existing view's fields |
| `push_spreadsheet_view` | Create or replace a view: title, fields (`text`, `number`, `currency`, `percent`, `date`), records, optional formulas and key field |
| `update_records` | Patch records by `_id` or natural key; `upsert` inserts new ones; formulas recalculate |
| `list_views`, `get_view` | Read views back |

- **Formulas** are named-field expressions such as `margin = (revenue - cost) / revenue`. The app recalculates them whenever values change. A safe parser handles them (no `eval`), and dividing by zero gives an empty value.
- **Validation** is strict, and errors tell the assistant how to fix them, e.g. `records[3].close_date: must be ISO YYYY-MM-DD, got "Q1"`.
- **Live refresh:** the **AI connections (MCP)** tab updates as the assistant writes. Every tool call returns a link to the view. Other UIs can subscribe to Server-Sent Events at `/events`.

**Connecting:**
- **Claude Desktop, Claude Code, Copilot in VS Code and Gemini CLI** start the server over stdio, so nothing listens on the network. The tab shows the exact config for each one.
- **Claude.ai, ChatGPT (developer mode) and Copilot Studio** connect over HTTPS. Run a tunnel such as `cloudflared tunnel --url http://127.0.0.1:8765` and start the server from the tab with the tunnel URL. Paste `<tunnel>/mcp` into the app. It signs in with OAuth 2.1 + PKCE (dynamic client registration), and you approve each connection with a one-time 8-digit code shown in DataClean Studio.
- **API tokens** (`dcs_…`, per workspace) also work as a `Bearer` header. Only their hash is stored, and you can revoke them.

The HTTP server only listens on 127.0.0.1 and rejects requests without a token. It also has DNS-rebinding protection. Views are stored AES-256-GCM encrypted.

Command line: `python mcp_server.py stdio` · `python mcp_server.py http --port 8765 [--public-url https://…]` · `python mcp_server.py token "name"`

## Local AI models (GGUF)

1. Install llama.cpp bindings: `install_ai_windows.bat`, or see `requirements-ai.txt` for GPU builds.
2. Get an **instruct** model in GGUF format. A 3–8B model in Q4_K_M quantization is a good balance on a laptop, for example Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct, Phi-3.5-mini-instruct or Mistral-7B-Instruct.
3. Copy it into `models/` (best for multi-GB files), point to it by path, or upload it in the AI tab.
4. Choose the context window (8192 is a good default) and GPU layers (0 = CPU, -1 = all on GPU), then click **Load model**.

The AI never edits data directly. It produces a mapping table or step proposals, you review them, and the app applies them as normal Applied Steps. This makes them reproducible and usable in the SQL export.

---

## Automated tests

```bash
pip install -r requirements.txt pytest
python -m pytest -q
```

There are 34 tests, plus a real PostgreSQL run in CI:
- **Engine** (`tests/test_core.py`): each cleaning operation, quarantine, the 1% row-loss warning, recipes, domain-specific recommendations, the read-only query guard, the "never overwrite the source" guard, SQL results matching pandas on SQLite, the AI output constraints, drift and guide search.
- **Security** (`tests/test_security.py`): encryption round-trip and tamper detection, TLS settings per driver, insecure URLs refused, in-memory uploads, the HTTPS certificate, and in-database cleaning on real PostgreSQL matching the app.
- **App flows** (`tests/test_app.py`): load data, apply fixes, export Excel; then connect to a database, run SQL in it, and write back.

GitHub Actions runs them on Windows, macOS and Linux for every push. Installers are only published when the tests pass. If you work with an AI assistant: run the tests after every change and paste any failure back into the chat. See [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md).

## Reproduce a cleaning run without the UI

```bash
python run_recipe.py messy_customers_recipe.json raw.csv clean.csv --quarantine rejects.csv
```

## Project layout

```
app.py                 Streamlit UI
core/steps.py          45 operations, Applied Steps pipeline, quarantine
core/profile.py        profiling, sentinel / fuzzy-label / PII detection
core/recommend.py      guide-based recommendations by role and analysis type
core/sources.py        file readers, database connections, safe write-back
core/sqlgen.py         recipe → SQL compiler for 10 dialects
core/llm.py            llama.cpp loader, AI normalizer and planner
core/drift.py          PSI / KS / schema drift
core/secure.py         TLS for databases, HTTPS certificate, AES-256-GCM encryption of downloads
core/skins.py          app skins
core/report.py         cleaning log, Excel workbook
core/views.py          MCP view store: validation, formulas, encrypted storage, tokens, OAuth
core/pipeline.py       dbt-style pipelines: DAG, selectors, data tests, scheduler files
pipeline.py            pipeline CLI (init / ls / run / test / build / schedule)
mcp_server.py          MCP server (stdio + Streamable HTTP, OAuth 2.1, API tokens, SSE)
guides/                the 10 role guides (searchable in the app)
samples/               messy CSV + SQLite warehouse for trying things out
tests/                 python -m pytest -q
installers/            build.py + Windows (.bat, NSIS .nsi) and macOS (.command) launchers
PROJECT_CONTEXT.md     tech stack, structure and current status, for picking up work in a new AI chat
```

## Limits
- In-app cleaning holds data in memory. Load up to a few million rows, or use the row limit and in-database SQL for bigger tables.
- Excel export is capped at 1,048,575 rows per sheet. Use CSV or Parquet for larger results.
- Multiple imputation (MICE), KNN imputation and entity resolution beyond fuzzy label grouping are recommended but not built in. Export the data and use your statistics tooling.
