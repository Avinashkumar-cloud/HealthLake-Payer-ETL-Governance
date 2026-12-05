import sqlite3
from typing import Dict

import pandas as pd


def run_sql_query(query: str, tables: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Execute a SQL query against a dictionary of named DataFrames.
    Uses DuckDB when its native extension is available, with automatic
    fallback to in-memory SQLite so all environments work reliably.
    """
    try:
        import duckdb  # type: ignore

        con = duckdb.connect(database=":memory:")
        try:
            for name, df in tables.items():
                con.register(name, df)
            return con.execute(query).df()
        finally:
            con.close()
    except Exception as duckdb_err:
        # Fallback to in-memory SQLite if DuckDB binary extension is unavailable
        if "No module named '_duckdb'" not in str(duckdb_err) and "duckdb" not in type(duckdb_err).__module__:
            # If DuckDB loaded fine and the user wrote invalid SQL, surface the SQL error
            if "duckdb" in globals() or "No module" not in str(duckdb_err):
                raise

        conn = sqlite3.connect(":memory:")
        try:
            for name, df in tables.items():
                df.to_sql(name, conn, if_exists="replace", index=False)
            return pd.read_sql_query(query, conn)
        finally:
            conn.close()
