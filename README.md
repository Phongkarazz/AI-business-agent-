<div align="center">
  <img src="docs/assets/veraxus-logo.svg" width="64" height="64" alt="Veraxus Logo" />
  <h1>Veraxus</h1>
  <p>
    <strong>Autonomous AI Business Analytics Assistant for Vietnamese SMEs</strong><br />
    Ask in plain Vietnamese or English — get SQL-verified answers, adaptive dashboards, anomaly alerts, and time-series forecasts without writing SQL or exposing raw ledgers.
  </p>

  <p>
    <a href="https://veraxus-agent.streamlit.app/"><img src="https://img.shields.io/badge/Live_Demo-Streamlit_Cloud-0068FF?style=flat-square&labelColor=0B1220&logo=streamlit&logoColor=white" alt="Live Demo" /></a>
    <img src="https://img.shields.io/badge/Python-3.11+-0284C7?style=flat-square&labelColor=0B1220&logo=python&logoColor=white" alt="Python 3.11+" />
    <img src="https://img.shields.io/badge/API-FastAPI_SSE-0EA5E9?style=flat-square&labelColor=0B1220&logo=fastapi&logoColor=white" alt="FastAPI SSE" />
    <img src="https://img.shields.io/badge/UI-Streamlit-1E40AF?style=flat-square&labelColor=0B1220&logo=streamlit&logoColor=white" alt="Streamlit" />
    <img src="https://img.shields.io/badge/Offline_AI-Ollama_3B-0F766E?style=flat-square&labelColor=0B1220" alt="Ollama 3B Offline" />
    <img src="https://img.shields.io/badge/Tests-175_Passing-10B981?style=flat-square&labelColor=0B1220" alt="175 Tests Passing" />
  </p>

  <p>
    <a href="https://veraxus-agent.streamlit.app/"><strong>Live Demo</strong></a> ·
    <a href="#product-showcase">Showcase</a> ·
    <a href="#system-architecture">Architecture</a> ·
    <a href="#local-offline-ai--evaluation-ml">Offline AI</a> ·
    <a href="#fastapi-backend--sse-api">API</a> ·
    <a href="#quickstart">Quickstart</a>
  </p>

  <br />

  <img src="docs/screenshots/02_adaptive_dashboard.png" width="100%" alt="Veraxus Adaptive KPI Dashboard on Yến Sào Khánh Hòa SQLite dataset" />
  <br />
  <em>Adaptive BI dashboard generated automatically from the <strong>Yến Sào Khánh Hòa</strong> SME database (82 rows across 4 tables, 803.5M đ total revenue, 185.0M đ receivables, 77.0% collected, rendered in 36 ms).</em>
</div>

---

## Impact at a Glance

<table>
  <tr>
    <td width="25%" align="center" valign="top">
      <strong>SQL-First Math</strong><br />
      <sub>Read-only <code>SELECT</code> / <code>WITH</code><br />+ up to 3 silent repairs</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <strong>16+ SME Rules</strong><br />
      <sub>Cancelled/returned exclusion,<br />shorthand, lunar dates &amp; refusal</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <strong>Hybrid Privacy</strong><br />
      <sub>Schema-only cloud (<code>2.5–4K</code> tokens)<br />or 100% offline <code>0 VND</code> local AI</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <strong>175 Automated Tests</strong><br />
      <sub>Unit, integration &amp; ML checks<br />+ 10 data-privacy checks</sub>
    </td>
  </tr>
</table>

### Why Veraxus

Small and mid-sized businesses in Vietnam already record daily transactions across spreadsheets and POS exports (`KiotViet`, `Sapo`, `MISA`), yet turning those files into trustworthy answers still costs hours of manual merging or a full-time analyst salary (`VND 9.7–23.4M/month`). Veraxus works **next to the POS rather than replacing it**:

- **Messy-file & cross-source ingestion (`server/engine/loader/`):** Parses multi-sheet `.xlsx`, `.csv`, `.sqlite`, and `.db` files with merged headers, mixed date formats (`dd/mm/yyyy` and Excel serials), multi-period `source_sheet` history, leading-zero phone numbers (`09xx...`), signed bank/e-wallet cashflows, and optional `README.md` business rules.
- **Auditable, verified answers:** Every figure is computed by the database itself — never guessed by LLM prose — and surfaced alongside the raw result table and executable SQL query so owners and accountants can audit the math at any time.
- **16+ Vietnamese SME operating rules:** Automatically filters cancelled/returned orders, prevents join fan-out double counting (`COUNT(DISTINCT ...)`), ranks negative outflows correctly (`SUM(ABS(...))`), understands unaccented shorthand (`"dthu hnay"`, `"sp"`), resolves lunar-solar dates, and refuses to fabricate numbers when a required column is missing.
- **Schema-only cloud privacy + zero-network offline mode:** Cloud providers (`Gemini`, `OpenRouter`, `Qwen`) receive only table schema and minimal query context (`~2,500–4,000` input tokens) — never the full raw ledger. Privacy-sensitive organizations run locally through **Ollama** (`qwen2.5-coder:3b` default or fine-tuned `veraxus-coder:3b` GGUF) with zero outbound network traffic.

---

## Product Showcase

<table width="100%">
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/01_workspace_overview.png" width="100%" alt="Veraxus dark-mode workspace overview" />
      <br />
      <strong>1. Clean Dark-Mode Workspace</strong><br />
      <sub>Single-line sidebar (<code>+ Chat Mới</code>, <code>Thiết lập</code>, <code>Dashboard CSDL</code>), table inspector (<code>chi_tiet_don_hang</code>, 6 columns), <code>VI</code>/<code>EN</code> switch, voice input, and 3 category executive query cards.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/02_adaptive_dashboard.png" width="100%" alt="Veraxus adaptive KPI dashboard" />
      <br />
      <strong>2. Adaptive Dashboard &amp; Full-Visibility KPIs</strong><br />
      <sub>Four equal-height, zero-truncation KPI cards (<code>803,500,000 đ</code> total, <code>185,000,000 đ</code> unpaid receivables, top status <code>Còn nợ gối đầu</code> at <code>68.5%</code>, <code>82 rows · 4 tables</code>) synced with interactive monthly trend and ranking charts.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/03_verified_chat_bi_tabs.png" width="100%" alt="Veraxus verified chat chart with anomaly alert and BI tabs" />
      <br />
      <strong>3. Offline Verified Chat &amp; Mounted BI Tabs</strong><br />
      <sub>Executed locally on <strong>Ollama (<code>qwen2.5-coder:3b</code>)</strong>: daily revenue trend (<code>Sep 2023 – Apr 2024</code>), automatic anomaly alert (<code>3</code> anomalies detected), and full mounted tabs (<code>Bảng số liệu &amp; Báo cáo</code>, <code>Insight &amp; Hành động</code>, <code>Dự báo xu hướng</code>).</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/04_onboarding_and_sources.png" width="100%" alt="Veraxus onboarding and multi-source configuration" />
      <br />
      <strong>4. Balanced Onboarding &amp; Source Setup</strong><br />
      <sub>Two-column setup with quick-start demo launcher (<em>Awesome Chocolates</em>, local <code>veraxus-coder:3b</code>) alongside <em>Yến Sào Khánh Hòa</em>, multi-file <code>.xlsx</code>/<code>.csv</code>/<code>.sqlite</code> upload, and local/remote MySQL configuration.</sub>
    </td>
  </tr>
</table>

---

## System Architecture

Veraxus is organized as a decoupled Python monorepo separating the Streamlit web interface (`apps/web/`), the FastAPI SSE backend and analytical engine (`server/`), and the offline training/evaluation pipeline (`ml/`).

```mermaid
flowchart LR
    UI["apps/web\nStreamlit UI, Adaptive KPIs,\nPlotly Charts & Streaming Steps"] --> API["server/api\nFastAPI v1 + SSE Stream\n& Persistent SQLite Sessions"]
    API --> ENG["server/llm + server/engine\nSchema Linker, Multi-turn QueryState,\n5-Stage Maker-Checker & Read-Only SQL"]
    ENG --> SB["Safe Execution\nSQLite / MySQL (SELECT/WITH)\n+ Python Sandbox & 3 Silent Repairs"]
    SB --> MA["server/multi_agent + server/analytics\nIQR/Z-Score Anomalies, Holt-Winters ETS,\nPDF / Excel / Telegram / Email Export"]
    UI -.-> ML["ml/\nParity v2 SFT + When2Call DPO\n-> Ollama veraxus-coder:3b"]
```

### Core Capabilities

| Capability | Implementation Highlights |
| :--- | :--- |
| **Multi-turn Agent & Streaming UI** | Structured `QueryState` + SQLite-persisted conversation history (`server/database/session_store.py`, `server/llm/query_state.py`), rendered with Claude-style streaming action steps (`apps/web/ui/stream_renderer.py`) and full BI tabs mounted on completion. |
| **4 AI Providers + Offline Mode** | **Ollama** (local offline `qwen2.5-coder:3b` default / fine-tuned `veraxus-coder:3b`), **Google Gemini** (`thinking_budget=0` + `504` fallback), **OpenRouter**, and **Alibaba Qwen**. |
| **Maker-Checker Guardrails** | Preflight missing-column abstention, `16+` SME semantic checks, read-only SQL sanitizer (`SELECT`/`WITH` only), up to `3` silent self-repair retries, and a controlled Python sandbox for matrix/compound metrics. |
| **Adaptive BI Dashboard & KPIs** | Auto-generated KPI cards with equal-height responsive wrapping (zero ellipsis truncation across arbitrary schemas), synced order-status filters, and zoomable Plotly Bar/Line/Donut/Scatter charts. |
| **Anomaly Alerts & Forecasting** | `IQR` / `Z-score` outlier detection, period-over-period spikes/drops, revenue concentration warnings (`> 50%`), and **Holt-Winters / Exponential Smoothing (ETS)** forecasts with `95%` confidence intervals. |
| **Bilingual UI & 1-Click Sharing** | Full `vi` / `en` localization (`server/shared/i18n/`), Web Speech API voice input, and `CSV` / `Excel` / `PDF` (ReportLab with bundled Unicode fonts) export plus **Telegram Bot** and **Email (SMTP)** delivery. |

---

## Local Offline AI & Evaluation (`ml/`)

To prevent train-inference distribution shift and over-refusal on compact 3B models, the `ml/` package provides a reproducible **Parity v2** dataset pipeline and a mandatory **A/B Regression Gate** (full guide in [`ml/training/README.md`](ml/training/README.md)):

- **Parity v2 Synthetic Dataset (`ml/training/datasets_v2/manifest.json`):** Built from the exact runtime prompt builder (`server.llm.prompts.build_sql_prompt_parts(compact=True)`) across 5 domains (`demo_chocolate`, `demo_yen_sao`, `cafe_pho_viet`, `nha_thuoc_an_tam`, `vlxd_minh_phat`):
  - `1,610` SFT training examples (`6.21%` unanswerable ratio) and `140` SFT validation examples
  - `360` When2Call DPO preference pairs (`70%` anti-over-refusal, `8.06%` true-refusal)
  - `0` hold-out leakage (`113` golden exclusions applied, `60` invalid SQL candidates dropped)
- **Colab L4 to Ollama GGUF (`ml/training/train_colab_l4.py`):** LoRA rank `16`, SFT learning rate `8e-5`, DPO learning rate `5e-6`, inference temperature `0.1`, exported as `Q4_K_M` GGUF (`num_ctx 8192`).
- **120-Case Golden Hold-out Gate (`ml/eval/golden_holdout_v1.jsonl`):** Measures Execution Accuracy (`EX`), False Refusal Rate (`FRR`), and True Refusal Rate (`TRR`) via `scripts/eval_golden.py`. A fine-tuned candidate promotes over the `qwen2.5-coder:3b` baseline only when `EX >= baseline`, `FRR` increase `<= +2%`, and `TRR >= 90%`.

---

## FastAPI Backend & SSE API

Versioned REST and Server-Sent Events endpoints defined in `server/api/routes.py` (OpenAPI docs at `http://localhost:8000/docs`):

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/healthz` | Service health check |
| `GET` | `/api/v1/schema?source=...` | Inspect table and column schema summary for a data source |
| `GET` | `/api/v1/dashboard/overview?source=...` | Fetch adaptive dashboard overview payload and KPIs |
| `POST` | `/api/v1/query` | Execute a synchronous analytics query turn (`history` & `session_id`) |
| `POST` | `/api/v1/query/stream` | Stream structured AI agent events over SSE (`text/event-stream`) |
| `POST` | `/api/v1/sessions` | Create a persistent SQLite chat session |
| `GET` | `/api/v1/sessions` | List recent sessions (filterable by `source`, `limit`) |
| `GET` | `/api/v1/sessions/{session_id}` | Fetch session metadata and full turn history |
| `DELETE` | `/api/v1/sessions/{session_id}` | Delete a persisted chat session |

<details>
  <summary><strong>View full monorepo structure</strong></summary>

```text
ai-business-agent/
├── app.py                              # Root Streamlit entrypoint
├── Dockerfile                          # Multi-port container (Streamlit :8501 / FastAPI :8000)
├── requirements*.txt                   # Split manifests (base, server, web, ml)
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
│   ├── analytics/                      # IQR/Z-score anomalies, Holt-Winters ETS, PDF/XLSX export
│   ├── database/                       # SQLite/MySQL connectors, upload workspaces, session store, demos
│   └── shared/                         # Config store, column labels & bilingual i18n (vi / en)
├── ml/
│   ├── data_gen/                       # Synthetic & Parity v2 SFT/DPO dataset generators
│   ├── eval/                           # 120-case golden hold-out set, EX/FRR/TRR scorer & splits
│   └── training/                       # Colab L4 notebook, training script, Modelfile & .jsonl.gz sets
├── data/seeds/                         # 3 Vietnamese SME workspaces + Yen Sao & Northwind seeds
├── scripts/                            # eval_golden.py, benchmark_agent.py & seed builders
├── docs/                               # Brand SVG, uniform screenshots, ADR-0001 & product.specifics.md
└── tests/                              # 175 automated tests (unit, integration, ml)
```

</details>

---

## Quickstart

### 1. Streamlit Web UI (Local)

```bash
git clone https://github.com/Phongkarazz/AI-business-agent-.git
cd AI-business-agent-
pip install -r requirements.txt
streamlit run app.py
```

Choose a built-in demo dataset (*Awesome Chocolates*, *Yến Sào Khánh Hòa*, or Vietnamese SME workspaces) or upload your own `.xlsx`/`.csv`/`.sqlite` files, then pick a Cloud API key or local **Ollama**.

### 2. FastAPI SSE Backend

```bash
pip install -r requirements-server.txt
uvicorn server.api.app:app --host 0.0.0.0 --port 8000
```

### 3. 100% Offline AI via Ollama

Install [Ollama](https://ollama.com/) and pull the verified default model (`ollama pull qwen2.5-coder:3b`), or import the fine-tuned `veraxus-coder:3b` GGUF artifact (see [`ml/training/README.md`](ml/training/README.md)):

```bash
bash ml/training/import_to_ollama.sh ~/Downloads/veraxus-coder-3b-q4_k_m.gguf veraxus-coder:3b
```

### 4. Docker

```bash
docker build -t veraxus-app .
# Streamlit UI on :8501
docker run -p 8501:8501 veraxus-app
# FastAPI SSE backend on :8000
docker run -p 8000:8000 veraxus-app uvicorn server.api.app:app --host 0.0.0.0 --port 8000
```

---

## Automated Testing & Regression Gate

Pass `-t .` to `unittest discover` so `tests/ml/` does not shadow the top-level `ml/` package:

```bash
# Run full unit, integration, and ML pipeline suite (175 tests)
python3 -m unittest discover -s tests -t . -p "test_*.py"

# Run golden hold-out baseline + A/B regression gate
python3 scripts/eval_golden.py --provider ollama --model qwen2.5-coder:3b --output .runtime/golden_qwen25.json
python3 scripts/eval_golden.py --provider ollama --model veraxus-coder:3b --baseline .runtime/golden_qwen25.json
```

Latest verified run: **175 tests passed (`OK, skipped=1`)**.

---

## Roadmap

| Phase | Milestone | Focus |
| :--- | :--- | :--- |
| **01 · Live** | **MVP** | Excel/CSV/SQLite/MySQL ingestion, 5-stage maker-checker SQL engine, FastAPI SSE backend with persistent sessions, offline Ollama (`qwen2.5-coder:3b` / `veraxus-coder:3b`), adaptive full-visibility dashboard, anomaly & ETS forecasting, PDF/Excel/Telegram export. |
| **02 · Next** | **Connect** | One-click Google Sheets sync, direct `KiotViet`/`Sapo`/`MISA` export workflows, role-based access, and scheduled Zalo/Telegram briefings. |
| **03 · Planned** | **Specialise** | Vertical template packs and KPI libraries for Pharmacy, F&B, and Building Materials. |
| **04 · Future** | **Platform** | Consent-based industry benchmarks, accounting-firm multi-client plans, and private-server/local-AI bundles. |
