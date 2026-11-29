"""LangChain LCEL Intent Routing, Text-to-SQL, and Insights Generation pipeline."""

import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from .db_builder import get_schema_summary

INTENT_PROMPT = ChatPromptTemplate.from_template(
    "Classify the user request as exactly one of: 'Need SQL', 'Non SQL', or 'Other'.\n"
    "- 'Need SQL': requires fetching stock prices or financial statement data from the database.\n"
    "- 'Non SQL': asks about what tables or columns exist in the database.\n"
    "- 'Other': unrelated to the stock database.\n\n"
    "Schema:\n{schema}\n\nRequest: {query}\nClassification:"
)

SQL_PROMPT = ChatPromptTemplate.from_template(
    "You are a SQLite expert. Given the schema and user request, output ONLY a valid "
    "read-only SQLite SELECT query (no markdown fences, no explanation).\n\n"
    "Schema:\n{schema}\n\nRequest: {query}\nSQL:"
)

INSIGHT_PROMPT = ChatPromptTemplate.from_template(
    "Given the user request, the executed SQL query, and the resulting rows, "
    "provide a clear, concise financial insight.\n\n"
    "Request: {query}\nSQL: {sql}\nResults:\n{rows}\n\nInsight:"
)


@dataclass
class QueryOutcome:
    """Structured output of the LLM SQL & Insights pipeline."""

    intent: str
    sql_query: str | None
    dataframe: pd.DataFrame | None
    answer: str


def build_llm(
    provider: str = "groq",
    groq_model: str = "llama-3.1-8b-instant",
    openai_model: str = "gpt-4o-mini",
    temperature: float = 0.0,
) -> Any:
    """Instantiate ChatGroq or ChatOpenAI depending on provider."""
    if provider == "openai":
        if not os.environ.get("OPENAI_API_KEY"):
            raise EnvironmentError("OPENAI_API_KEY environment variable is not set.")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=openai_model, temperature=temperature)

    if not os.environ.get("GROQ_API_KEY"):
        raise EnvironmentError("GROQ_API_KEY environment variable is not set.")
    from langchain_groq import ChatGroq

    return ChatGroq(model=groq_model, temperature=temperature)


def _clean_sql(raw_sql: str) -> str:
    cleaned = raw_sql.strip()
    if cleaned.startswith("```"):
        lines = [ln for ln in cleaned.splitlines() if not ln.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    return cleaned


def run_nl_query(query: str, db_path: str | Path, llm: Any) -> QueryOutcome:
    """Route a natural-language query through Intent -> Text-to-SQL -> SQLite -> Insights."""
    schema = get_schema_summary(db_path)
    parser = StrOutputParser()

    intent = (INTENT_PROMPT | llm | parser).invoke({"schema": schema, "query": query}).strip()
    low_intent = intent.lower()

    if "non sql" in low_intent:
        return QueryOutcome(
            intent="Non SQL",
            sql_query=None,
            dataframe=None,
            answer=f"Available database tables:\n\n{schema}",
        )
    if "need sql" not in low_intent:
        return QueryOutcome(
            intent="Other",
            sql_query=None,
            dataframe=None,
            answer=(
                "This request appears outside the scope of the "
                "stock prices & fundamentals database."
            ),
        )

    raw_sql = (SQL_PROMPT | llm | parser).invoke({"schema": schema, "query": query})
    sql_query = _clean_sql(raw_sql)
    if not sql_query.lower().lstrip().startswith("select"):
        return QueryOutcome(
            intent="Need SQL",
            sql_query=sql_query,
            dataframe=None,
            answer=f"Blocked non-SELECT query for safety: {sql_query}",
        )

    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(sql_query, conn)

    rows_preview = df.head(20).to_string(index=False) if not df.empty else "(no rows returned)"
    answer = (INSIGHT_PROMPT | llm | parser).invoke(
        {"query": query, "sql": sql_query, "rows": rows_preview}
    ).strip()

    return QueryOutcome(intent="Need SQL", sql_query=sql_query, dataframe=df, answer=answer)
