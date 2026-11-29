"""Unit tests for M5 SQLite builder and Text-to-SQL Insights pipeline."""

import sqlite3

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from m5_insights.db_builder import get_schema_summary
from m5_insights.query_pipeline import run_nl_query


def _create_sample_db(db_path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE stock_prices (date TEXT, close REAL, symbol TEXT)")
        conn.execute("INSERT INTO stock_prices VALUES ('2025-01-01', 3500.0, 'TCS')")
        conn.execute("INSERT INTO stock_prices VALUES ('2025-01-01', 1500.0, 'INFY')")


def test_nl_query_need_sql_and_safety_guard(tmp_path) -> None:
    db = tmp_path / "test.sqlite"
    _create_sample_db(db)
    assert "stock_prices" in get_schema_summary(db)

    fake_llm = FakeListChatModel(
        responses=[
            "Need SQL",
            "SELECT symbol, close FROM stock_prices ORDER BY close DESC LIMIT 1",
            "TCS has the highest closing price at 3500.0.",
        ]
    )
    out = run_nl_query("Which stock had the highest close?", db_path=db, llm=fake_llm)
    assert out.intent == "Need SQL"
    assert out.dataframe is not None
    assert out.dataframe.iloc[0]["symbol"] == "TCS"
    assert "3500.0" in out.answer


def test_nl_query_blocks_non_select(tmp_path) -> None:
    db = tmp_path / "test.sqlite"
    _create_sample_db(db)

    fake_llm = FakeListChatModel(responses=["Need SQL", "DROP TABLE stock_prices"])
    out = run_nl_query("Delete all rows", db_path=db, llm=fake_llm)
    assert "Blocked non-SELECT" in out.answer
