# M5: Leveraging LLMs for Querying & Insights Generation

End-to-end **Text-to-SQL + Insights Generation** application over Nifty 50 stock prices and financial statements (`stock_db.sqlite`), powered by LangChain LCEL, Groq / OpenAI, and a **Chainlit** chat interface.

## Why This Project Exists & What You Learn

- **Structured Data Ingestion**: Transform nested stock price & financial statement `.pkl` files (`income_statement`, `balancesheet_statement`, `cashflow_statement`) into a queryable SQLite database.
- **Intent Routing & Safe Text-to-SQL**: Classify queries into `Need SQL`, `Non SQL`, or `Other`, generate read-only `SELECT` queries grounded in live `sqlite_master` schemas, and block destructive SQL (`DROP`/`DELETE`/`UPDATE`).
- **Conversational Analytics**: Serve SQL-backed financial insights in a **Chainlit** web app.

## Architecture Diagram

```mermaid
flowchart TD
    User["Natural Language Query"] --> Router["1. Intent Classifier<br/>(Need SQL | Non SQL | Other)"]
    Router -->|"Non SQL"| Schema["Return SQLite Schema Summary"]
    Router -->|"Other"| Reject["Out-of-Scope Response"]
    Router -->|"Need SQL"| GenSQL["2. Text-to-SQL Generator<br/>(grounded in sqlite_master)"]
    GenSQL --> Guard{"Read-only SELECT?"}
    Guard -->|"No"| Block["Block Unsafe SQL"]
    Guard -->|"Yes"| Exec["3. Execute on stock_db.sqlite"]
    Exec --> Insight["4. LLM Insight Generator"]
    Insight --> UI["Chainlit Chat UI / CLI"]
```

## Setup & Usage

```bash
uv sync

# 1. Build stock_db.sqlite from data/*.pkl
uv run python scripts/build_stock_db.py --config configs/insights_app.yaml

# 2. Query via CLI (set GROQ_API_KEY or OPENAI_API_KEY)
export GROQ_API_KEY="your_groq_key"
uv run python scripts/run_query.py --config configs/insights_app.yaml --query "Top 5 symbols by average close?"

# 3. Launch Chainlit conversational UI
uv run chainlit run scripts/chainlit_app.py

# Lint & tests
make lint
make test
```

## Datasets, Sources & Licences

| Dataset | Source & Scope | Licence / Terms | What Is Used |
|---|---|---|---|
| **NSE Stock Prices & Fundamentals** | Fetched on demand from **Yahoo Finance** via [`yfinance`](https://github.com/ranaroussi/yfinance) (`scripts/build_stock_db.py`) | Yahoo Finance API terms (personal/educational use; no market data is redistributed in this repo) | Stored locally as safe CSVs (`data/*.csv`, gitignored—no `.pkl` files) and loaded into 4 SQLite tables (`stock_prices`, `income_statement`, `balancesheet_statement`, `cashflow_statement`). |
