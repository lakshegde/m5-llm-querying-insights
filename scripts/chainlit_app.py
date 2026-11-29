"""Chainlit conversational UI for Stock Prices & Fundamentals Insights."""

from pathlib import Path

import chainlit as cl
import yaml

from m5_insights.db_builder import build_stock_database
from m5_insights.query_pipeline import build_llm, run_nl_query

CFG_PATH = Path("configs/insights_app.yaml")


@cl.on_chat_start
async def on_chat_start() -> None:
    cfg = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8")) or {}
    db_path = Path(cfg.get("db_path", "stock_db.sqlite"))
    if not db_path.exists():
        build_stock_database(data_dir=cfg.get("data_dir", "data"), db_path=db_path)
    cl.user_session.set("cfg", cfg)
    await cl.Message(
        content="Ready! Ask any question about Nifty 50 stock prices or financial statements."
    ).send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    cfg = cl.user_session.get("cfg") or {}
    try:
        llm = build_llm(
            provider=str(cfg.get("provider", "groq")),
            groq_model=str(cfg.get("groq_model", "llama-3.1-8b-instant")),
            openai_model=str(cfg.get("openai_model", "gpt-4o-mini")),
            temperature=float(cfg.get("temperature", 0.0)),
        )
    except EnvironmentError as exc:
        await cl.Message(content=f"Configuration error: {exc}").send()
        return

    outcome = run_nl_query(
        message.content,
        db_path=cfg.get("db_path", "stock_db.sqlite"),
        llm=llm,
    )
    parts = [f"**Intent:** `{outcome.intent}`"]
    if outcome.sql_query:
        parts.append(f"**Generated SQL:**\n```sql\n{outcome.sql_query}\n```")
    parts.append(f"**Insight:**\n{outcome.answer}")
    await cl.Message(content="\n\n".join(parts)).send()
