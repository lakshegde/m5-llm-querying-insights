"""Build stock_db.sqlite from data/constituent_stock_*.pkl."""

import argparse
from pathlib import Path

import yaml

from m5_insights.db_builder import build_stock_database, get_schema_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build stock_db.sqlite from pickle files.")
    parser.add_argument("--config", type=Path, default=Path("configs/insights_app.yaml"))
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
    db = build_stock_database(
        data_dir=cfg.get("data_dir", "data"),
        db_path=cfg.get("db_path", "stock_db.sqlite"),
    )
    print(f"Built SQLite database at {db}\n")
    print(get_schema_summary(db)[:1200])


if __name__ == "__main__":
    main()
