"""Load cleaned Zippto Night Owl tables into SQLite (default) or PostgreSQL.

Usage:
    python src/load_db.py                   # loads into data/processed/zippto_analytics.db
    python src/load_db.py --target postgres # loads into PostgreSQL using .env credentials
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

from config import RAW_DIR, PROCESSED_DIR, SQLITE_DB_PATH, load_cost_sheet


def build_tables() -> dict[str, pd.DataFrame]:
    cost = load_cost_sheet()
    cost_df = pd.DataFrame([{
        "gross_margin_on_goods": float(cost["gross_margin_on_goods"]),
        "packaging_cost_per_order": float(cost["packaging_cost_per_order"]),
        "night_store_cost_per_store_per_night_inr": float(cost["night_store_cost_per_store_per_night_inr"]),
        "notes": cost["notes"],
    }])
    # Lightweight raw audit table for Q10/Q11 SQL queries
    raw_orders = pd.read_csv(
        RAW_DIR / "orders.csv",
        usecols=["order_id", "created_at", "source_system", "status", "is_test", "city"],
    )
    raw_orders["raw_was_utc"] = raw_orders["created_at"].astype("string").str.strip().str.endswith("Z")

    return {
        "raw_orders_audit": raw_orders,
        "orders_all_clean": pd.read_parquet(PROCESSED_DIR / "orders_all_clean.parquet"),
        "orders_delivered": pd.read_parquet(PROCESSED_DIR / "orders_delivered.parquet"),
        "refunds_linked": pd.read_parquet(PROCESSED_DIR / "refunds_linked.parquet"),
        "store_nights": pd.read_parquet(PROCESSED_DIR / "store_nights.parquet"),
        "rejected_rows": pd.read_parquet(PROCESSED_DIR / "rejected_rows.parquet"),
        "customers": pd.read_csv(RAW_DIR / "customers.csv"),
        "stores": pd.read_csv(RAW_DIR / "stores.csv"),
        "riders": pd.read_csv(RAW_DIR / "riders.csv"),
        "experiment_assignment": pd.read_csv(RAW_DIR / "experiment_assignment.csv"),
        "cost_rider_by_hour": pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv"),
        "cost_sheet": cost_df,
    }


def load_sqlite(tables: dict[str, pd.DataFrame]) -> None:
    if SQLITE_DB_PATH.exists():
        SQLITE_DB_PATH.unlink()
    conn = sqlite3.connect(SQLITE_DB_PATH)
    try:
        for name, df in tables.items():
            # Convert tz-aware datetimes to strings for clean SQLite storage
            df_out = df.copy()
            for col in df_out.columns:
                if pd.api.types.is_datetime64_any_dtype(df_out[col]):
                    df_out[col] = df_out[col].astype(str)
            df_out.to_sql(name, conn, if_exists="replace", index=False)
            print(f"  SQLite loaded {name}: {len(df_out):,} rows")

        # Helpful analytical indexes
        idx_sql = [
            "CREATE INDEX idx_del_since_night ON orders_delivered(since_launch, is_night)",
            "CREATE INDEX idx_del_city ON orders_delivered(city)",
            "CREATE INDEX idx_del_store_date ON orders_delivered(store_id, date_ist)",
            "CREATE INDEX idx_del_cust ON orders_delivered(customer_id)",
            "CREATE INDEX idx_del_cust_night ON orders_delivered(customer_id, since_launch, is_night)",
            "CREATE INDEX idx_del_exp ON orders_delivered(experiment_group)",
            "CREATE INDEX idx_exp_cust ON experiment_assignment(customer_id)",
            "CREATE INDEX idx_clean_status ON orders_all_clean(status)",
            "CREATE INDEX idx_clean_status_launch ON orders_all_clean(status, since_launch, time_band)",
            "CREATE INDEX idx_sn_store_date ON store_nights(store_id, date_ist)",
        ]
        for stmt in idx_sql:
            conn.execute(stmt)
        conn.commit()
    finally:
        conn.close()
    print(f"SQLite DB ready: {SQLITE_DB_PATH} ({SQLITE_DB_PATH.stat().st_size / 1e6:.1f} MB)")


def load_postgres(tables: dict[str, pd.DataFrame]) -> None:
    load_dotenv()
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    db = os.getenv("PGDATABASE", "zippto_analytics")
    user = os.getenv("PGUSER", "postgres")
    password = os.getenv("PGPASSWORD")
    if not password:
        raise RuntimeError(
            "PGPASSWORD is not set. Create a .env file from .env.example before running --target postgres."
        )
    url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"
    engine = create_engine(url)
    for name, df in tables.items():
        df.to_sql(name, engine, if_exists="replace", index=False, chunksize=10000, method="multi")
        print(f"  PostgreSQL loaded {name}: {len(df):,} rows")
    print(f"PostgreSQL DB ready: {host}:{port}/{db}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["sqlite", "postgres"], default="sqlite")
    args = parser.parse_args()
    tables = build_tables()
    if args.target == "sqlite":
        load_sqlite(tables)
    else:
        load_postgres(tables)


if __name__ == "__main__":
    main()
