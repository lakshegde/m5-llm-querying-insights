"""CLI entrypoint to run a natural-language query against stock_db.sqlite."""

import argparse
from pathlib import Path

import yaml

from m5_insights.query_pipeline import build_llm, run_nl_query


def main() -> None:
    parser = argparse.ArgumentParser(description="Query stock_db.sqlite using an LLM.")
    parser.add_argument("--config", type=Path, default=Path("configs/insights_app.yaml"))
    parser.add_argument(
        "--query",
        type=str,
        default="What are the top 5 stock symbols by average closing price?",
    )
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
    llm = build_llm(
        provider=str(cfg.get("provider", "groq")),
        groq_model=str(cfg.get("groq_model", "llama-3.1-8b-instant")),
        openai_model=str(cfg.get("openai_model", "gpt-4o-mini")),
        temperature=float(cfg.get("temperature", 0.0)),
    )
    outcome = run_nl_query(args.query, db_path=cfg.get("db_path", "stock_db.sqlite"), llm=llm)
    print(f"Intent: {outcome.intent}")
    if outcome.sql_query:
        print(f"SQL:\n{outcome.sql_query}\n")
    print(f"Answer:\n{outcome.answer}")


if __name__ == "__main__":
    main()
