"""Build SQLite database from safe CSV files (or fetch on demand via yfinance)."""

import sqlite3
from pathlib import Path

import pandas as pd

DEFAULT_SYMBOLS = ["TCS.NS", "INFY.NS", "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS"]
STATEMENT_TABLES = ("income_statement", "balancesheet_statement", "cashflow_statement")


def fetch_stock_csvs(
    data_dir: str | Path = "data",
    symbols: list[str] | None = None,
    period: str = "1y",
) -> Path:
    """Download OHLCV prices and financial statements from Yahoo Finance into safe CSVs."""
    import yfinance as yf

    root = Path(data_dir)
    root.mkdir(parents=True, exist_ok=True)
    tickers = symbols or DEFAULT_SYMBOLS

    price_frames: list[pd.DataFrame] = []
    income_frames: list[pd.DataFrame] = []
    balance_frames: list[pd.DataFrame] = []
    cashflow_frames: list[pd.DataFrame] = []

    for sym in tickers:
        ticker = yf.Ticker(sym)
        short = sym.split(".")[0]
        hist = ticker.history(period=period).reset_index()
        if not hist.empty:
            hist["symbol"] = short
            hist.columns = [str(c).lower().replace(" ", "_") for c in hist.columns]
            if "date" in hist.columns:
                hist["date"] = pd.to_datetime(hist["date"]).dt.strftime("%Y-%m-%d")
            price_frames.append(hist)

        for df_raw, bucket in (
            (ticker.financials, income_frames),
            (ticker.balance_sheet, balance_frames),
            (ticker.cashflow, cashflow_frames),
        ):
            if df_raw is not None and not df_raw.empty:
                t_df = df_raw.T.reset_index().rename(columns={"index": "date"})
                t_df["symbol"] = short
                t_df["date"] = pd.to_datetime(t_df["date"]).dt.strftime("%Y-%m-%d")
                t_df.columns = [str(c).lower().replace(" ", "_") for c in t_df.columns]
                bucket.append(t_df)

    if price_frames:
        pd.concat(price_frames, ignore_index=True).to_csv(root / "stock_prices.csv", index=False)
    for name, bucket in (
        ("income_statement", income_frames),
        ("balancesheet_statement", balance_frames),
        ("cashflow_statement", cashflow_frames),
    ):
        if bucket:
            pd.concat(bucket, ignore_index=True).to_csv(root / f"{name}.csv", index=False)

    return root


def build_stock_database(
    data_dir: str | Path = "data",
    db_path: str | Path = "stock_db.sqlite",
) -> Path:
    """Load stock price & fundamental CSVs (fetching via yfinance if missing) into SQLite."""
    data_root = Path(data_dir)
    prices_csv = data_root / "stock_prices.csv"
    if not prices_csv.exists():
        fetch_stock_csvs(data_dir=data_root)

    if not prices_csv.exists():
        raise FileNotFoundError(f"Missing {prices_csv} and unable to fetch data.")

    out_db = Path(db_path)
    if out_db.exists():
        out_db.unlink()

    with sqlite3.connect(out_db) as conn:
        for table_name in ("stock_prices", *STATEMENT_TABLES):
            csv_file = data_root / f"{table_name}.csv"
            if csv_file.exists():
                df = pd.read_csv(csv_file)
                df.columns = [str(c).lower() for c in df.columns]
                df.to_sql(table_name, conn, if_exists="replace", index=False)

    return out_db


def get_schema_summary(db_path: str | Path) -> str:
    """Return CREATE TABLE / column summary for all tables in the SQLite database."""
    with sqlite3.connect(db_path) as conn:
        tables = conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return "\n\n".join(f"-- {name}\n{sql}" for name, sql in tables if sql)
