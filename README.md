# Veraxus — Autonomous AI Business Analytics Assistant for Vietnamese SMEs

**Veraxus** turns messy Excel workbooks, POS exports (`KiotViet`, `Sapo`, `MISA`), and `SQLite`/`MySQL` databases into verified business answers, adaptive dashboards, anomaly alerts, and time-series forecasts — asked in plain Vietnamese or English, without writing SQL or exposing raw ledgers to the cloud.

**Live Demo:** [https://veraxus-agent.streamlit.app/](https://veraxus-agent.streamlit.app/) · **Repository:** [Phongkarazz/AI-business-agent-](https://github.com/Phongkarazz/AI-business-agent-)

![Veraxus Adaptive Dashboard on a 90,357-row Vietnamese retail dataset](docs/screenshots/02_adaptive_dashboard.png)

---

## Why Veraxus (Business Impact)

Small and mid-sized businesses in Vietnam already store daily transactions across spreadsheets and POS exports, yet turning those files into reliable answers still requires hours of manual merging or an analyst salary (`VND 9.7–23.4M/month`). Veraxus sits **next to the POS rather than replacing it**:

- **Cross-source & messy-file ready (`server/engine/loader/`):** Parses multi-sheet `.xlsx`/`.csv`/`.sqlite`/`.db` files with merged headers, mixed date formats (`dd/mm/yyyy` and Excel serials), multi-period `source_sheet` history, leading-zero phone numbers (`09xx...`), signed bank/e-wallet cashflows, and optional `README.md` shop rules.
- **SQL-first, verified math:** Every number is computed by the database in a read-only (`SELECT`/`WITH`) execution layer and exposed alongside its query and raw result table — never estimated by LLM prose.
- **16+ Vietnamese SME operating rules:** Automatically excludes cancelled and returned orders (for example, filtering out `3,942` cancelled/returned records on the `90,357`-row retail dashboard above), prevents join fan-out double counting (`COUNT(DISTINCT ...)`), ranks negative outflows correctly (`SUM(ABS(...))`), handles unaccented shorthand (`"dthu hnay"`, `"sp"`), resolves lunar-solar dates, and refuses to guess when a required column is missing.
- **Schema-only cloud privacy + 100% offline local AI:** Cloud providers (`Gemini`, `OpenRouter`, `Qwen`) receive only table schema and minimal context (`~2,500–4,000` input tokens) — never the full raw ledger. Privacy-sensitive businesses run locally through **Ollama** (`qwen2.5-coder:3b` or our fine-tuned `veraxus-coder:3b` GGUF model) with zero network calls and `0 VND` API cost.

---

## Product Showcase

| Main Workspace & Executive Prompts | Adaptive Dashboard (90K+ Rows) |
| :---: | :---: |
| ![Veraxus clean dark-mode workspace](docs/screenshots/01_workspace_overview.png) | ![Veraxus adaptive KPI dashboard](docs/screenshots/02_adaptive_dashboard.png) |
| Clean dark-mode UI, single-line sidebar (`+ Chat Mới`, `Thiết lập`, `Dashboard CSDL`), voice input, `VI`/`EN` toggle, and category query cards. | Four full-visibility, equal-height KPI cards (`5.54B đ` net with `-3,942` cancelled/returned orders excluded) synced with interactive Plotly trend and ranking charts. |

| Verified Chat, Anomaly Notice & Full BI Tabs | Multi-Source Onboarding & AI Configuration |
| :---: | :---: |
| ![Veraxus verified chat trend chart and BI tabs](docs/screenshots/03_verified_chat_bi_tabs.png) | ![Veraxus onboarding and source setup](docs/screenshots/04_onboarding_and_sources.png) |
| Daily revenue trend (`2026-06-01 – 2026-06-16`) with automatic anomaly flagging and mounted BI tabs (`Bảng số liệu & Báo cáo`, `Insight & Hành động`, `Dự báo xu hướng`). | One-click sample datasets (*Awesome Chocolates*, *Yến Sào Khánh Hòa*, plus 3 Vietnamese SME workspaces), multi-file `.xlsx`/`.csv`/`.sqlite`/`.db`/`.md` upload, and local/remote MySQL. |

---

## System Architecture

Veraxus is structured as a decoupled Python monorepo separating the web presentation layer (`apps/web/`), the FastAPI SSE backend and analytical engine (`server/`), and the offline training/evaluation pipeline (`ml/`):

```mermaid
flowchart LR
    UI["apps/web\nStreamlit UI, Adaptive KPIs,\nPlotly Charts & Streaming Steps"] --> API["server/api\nFastAPI v1 + SSE Stream\n& Persistent SQLite Sessions"]
    API --> ENG["server/llm + server/engine\nSchema Linker, Multi-turn QueryState,\n5-Stage Maker-Checker & Read-Only SQL"]
    ENG --> SB["Safe Execution\nSQLite / MySQL (SELECT/WITH)\n+ Python Sandbox & 3 Silent Repairs"]
    SB --> MA["server/multi_agent + server/analytics\nIQR/Z-Score Anomalies, Holt-Winters ETS,\nPDF / Excel / Telegram / Email Export"]
    UI -.-> ML["ml/\nParity v2 SFT + When2Call DPO\n-> Ollama veraxus-coder:3b"]
```

### Core Capabilities

| Capability | Implementation Details |
| :--- | :--- |
| **Multi-turn Agent & Streaming UI** | Structured `QueryState` + conversation history persisted in SQLite (`server/database/session_store.py`, `server/llm/query_state.py`), rendered with clean Claude-style streaming action steps (`apps/web/ui/stream_renderer.py`) and full BI tabs mounted on stream completion. |
| **4 AI Providers + Offline Fallback** | **Ollama** (local offline `qwen2.5-coder:3b` default / fine-tuned `veraxus-coder:3b`), **Google Gemini** (`thinking_budget=0` + `504` fallback), **OpenRouter**, and **Alibaba Qwen**. |
| **Maker-Checker Guardrails** | Preflight missing-column abstention, `16+` SME semantic checks, read-only SQL sanitizer (`SELECT`/`WITH` only), up to `3` silent self-repair loops, and a controlled Python sandbox for matrix/compound calculations. |
| **Adaptive BI Dashboard & KPIs** | Auto-generated KPI cards with equal-height responsive wrapping (zero text truncation across arbitrary databases), synced order-status filters between Dashboard and Chat, and zoomable Plotly Bar/Line/Donut/Scatter charts. |
| **Anomaly Detection & Forecasting** | `IQR` / `Z-score` outlier detection, period-over-period spikes/drops, revenue concentration warnings (`> 50%`), and **Holt-Winters / Exponential Smoothing (ETS)** forecasts with `95%` confidence intervals. |
| **Bilingual UI & One-Click Sharing** | Full `vi` / `en` localization (`server/shared/i18n/`), Web Speech API voice input, and `CSV` / `Excel` / `PDF` (ReportLab) export plus **Telegram Bot** and **Email (SMTP)** delivery. |

---

## FastAPI Backend & SSE API (`server/api/`)

Veraxus exposes a versioned REST and Server-Sent Events (SSE) API defined in `server/api/routes.py`:

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/healthz` | Service health check |
| `GET` | `/api/v1/schema?source=...` | Return inspected table/column schema summary for a data source |
| `GET` | `/api/v1/dashboard/overview?source=...` | Return adaptive dashboard overview payload and KPIs |
| `POST` | `/api/v1/query` | Execute a synchronous analytics query turn (supports `history` & `session_id`) |
| `POST` | `/api/v1/query/stream` | Stream structured AI agent events over SSE (`text/event-stream`) |
| `POST` | `/api/v1/sessions` | Create a persistent SQLite chat session |
| `GET` | `/api/v1/sessions` | List recent chat sessions (filterable by `source`, `limit`) |
| `GET` | `/api/v1/sessions/{session_id}` | Fetch full session metadata and turn history |
| `DELETE` | `/api/v1/sessions/{session_id}` | Delete a persisted chat session |

---

## Local Offline AI & Evaluation Pipeline (`ml/`)

To prevent train-inference distribution shift and over-refusal on compact 3B models, the **`ml/`** package ships a fully reproducible **Parity v2** dataset pipeline and a mandatory **A/B Regression Gate** (full guide in [`ml/training/README.md`](ml/training/README.md)):

- **Parity v2 Synthetic Dataset (`ml/training/datasets_v2/manifest.json`):** Built from the exact runtime prompt builder (`server.llm.prompts.build_sql_prompt_parts(compact=True)`) across 5 domains (`demo_chocolate`, `demo_yen_sao`, `cafe_pho_viet`, `nha_thuoc_an_tam`, `vlxd_minh_phat`):
  - `1,610` SFT training examples (`6.21%` unanswerable ratio)
  - `140` SFT validation examples
  - `360` When2Call DPO preference pairs (`70%` anti-over-refusal, `8.06%` true-refusal)
  - `0` hold-out leakage (`113` golden exclusions applied, `60` invalid SQL candidates dropped)
- **Colab L4 → Ollama GGUF Defaults (`ml/training/train_colab_l4.py`):** LoRA rank `16`, SFT learning rate `8e-5`, DPO learning rate `5e-6`, inference temperature `0.1`, exported as `Q4_K_M` GGUF (`num_ctx 8192`).
- **120-Case Golden Hold-out Benchmark (`ml/eval/golden_holdout_v1.jsonl`):** Evaluates Execution Accuracy (`EX`), False Refusal Rate (`FRR`), and True Refusal Rate (`TRR`) via `scripts/eval_golden.py`. A fine-tuned candidate replaces the `qwen2.5-coder:3b` baseline only when the gate passes (`EX >= baseline`, `FRR` increase `<= +2%`, `TRR >= 90%`).

---

## Project Structure

```text
ai-business-agent/
├── app.py                              # Root Streamlit entrypoint
├── Dockerfile                          # Multi-port container (Streamlit :8501 / FastAPI :8000)
├── requirements*.txt                   # Split dependency manifests (base, server, web, ml)
├── apps/
│   └── web/                            # Streamlit presentation layer & visualizations
│       ├── app.py                      # Main UI orchestrator & workspace routing
│       ├── assets/fonts/               # Bundled Unicode fonts for Vietnamese PDF export
│       ├── ui/                         # Branding, Onboarding, Sidebar, CRM Dashboard, Stream Renderer
│       └── visualization/              # Plotly smart charts, dashboard charts & zoom modal
├── server/
│   ├── api/                            # FastAPI v1 app, routes, Pydantic schemas & services
│   ├── engine/                         # Core SQL/data engine: loader, schema_context, temporal, sandbox
│   ├── llm/                            # Agent loop, Gemini tool loop, prompts, schema linker, memory
│   ├── multi_agent/                    # Supervisor, Data Auditor/Engineer, Anomaly & Strategy agents
│   ├── analytics/                      # IQR/Z-score anomaly checks, Holt-Winters ETS, PDF/XLSX export
│   ├── database/                       # SQLite/MySQL connectors, upload workspaces, session store, demos
│   └── shared/                         # Config store, column labels & bilingual i18n (vi / en)
├── ml/
│   ├── data_gen/                       # Synthetic & Parity v2 SFT/DPO dataset generators
│   ├── eval/                           # 120-case golden hold-out set, EX/FRR/TRR scorer & splits
│   └── training/                       # Colab L4 notebook, training script, Modelfile & .jsonl.gz sets
├── data/seeds/                         # 3 Vietnamese SME demo workspaces + Yen Sao & Northwind seeds
├── scripts/                            # eval_golden.py, benchmark_agent.py & seed builders
├── docs/                               # ADR-0001, product.specifics.md & README screenshots
└── tests/                              # 175 automated tests (unit, integration, ml)
```

---

## Quickstart

### 1. Run the Streamlit Web UI (Local)

```bash
git clone https://github.com/Phongkarazz/AI-business-agent-.git
cd AI-business-agent-
pip install -r requirements.txt
streamlit run app.py
```

Open the app, pick a built-in demo dataset (*Awesome Chocolates*, *Yến Sào Khánh Hòa*, or Vietnamese SME workspaces) or upload your own `.xlsx`/`.csv`/`.sqlite` files, then select either a Cloud API key or local **Ollama**.

### 2. Run the FastAPI SSE Backend

```bash
pip install -r requirements-server.txt
uvicorn server.api.app:app --host 0.0.0.0 --port 8000
```

Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

### 3. Run 100% Offline AI via Ollama

Install [Ollama](https://ollama.com/) and pull the verified default (`ollama pull qwen2.5-coder:3b`), or import the fine-tuned `veraxus-coder:3b` GGUF artifact (see [`ml/training/README.md`](ml/training/README.md)):

```bash
bash ml/training/import_to_ollama.sh ~/Downloads/veraxus-coder-3b-q4_k_m.gguf veraxus-coder:3b
```

### 4. Run with Docker

```bash
docker build -t veraxus-app .
# Default: Streamlit UI on :8501
docker run -p 8501:8501 veraxus-app
# Or override CMD to serve FastAPI on :8000
docker run -p 8000:8000 veraxus-app uvicorn server.api.app:app --host 0.0.0.0 --port 8000
```

---

## Automated Testing & Regression Gate

Always pass `-t .` to `unittest discover` so `tests/ml/` does not shadow the top-level `ml/` package:

```bash
# Run full unit, integration, and ML pipeline suite (175 tests)
python3 -m unittest discover -s tests -t . -p "test_*.py"

# Run golden hold-out baseline + A/B regression gate
python3 scripts/eval_golden.py --provider ollama --model qwen2.5-coder:3b --output .runtime/golden_qwen25.json
python3 scripts/eval_golden.py --provider ollama --model veraxus-coder:3b --baseline .runtime/golden_qwen25.json
```

Latest local verification: **175 tests passed (`OK, skipped=1`)**.

---

## Roadmap

1. **Phase 1 — MVP (Live):** Excel/CSV/SQLite/MySQL ingestion, 5-stage maker-checker SQL engine, FastAPI SSE backend with persistent sessions, offline Ollama (`qwen2.5-coder:3b` / `veraxus-coder:3b`), adaptive full-visibility dashboard, anomaly & ETS forecasting, PDF/Excel/Telegram export.
2. **Phase 2 — Connect:** One-click Google Sheets sync, direct `KiotViet`/`Sapo`/`MISA` export workflows, role-based access, and scheduled Zalo/Telegram briefings.
3. **Phase 3 — Specialise:** Industry template packs and KPI libraries for Pharmacy, F&B, and Building Materials.
4. **Phase 4 — Platform:** Consent-based benchmarks, accounting-firm multi-client plans, and private-server/local-AI bundles.
