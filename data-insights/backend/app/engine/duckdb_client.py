import time
import re
import threading
from typing import Dict, Any, List, Tuple
import duckdb
from pathlib import Path


class DuckDBQueryError(Exception):
    """Exception raised when a DuckDB analytical query fails."""
    pass


class DuckDBClient:
    """In-process DuckDB analytical execution client.

    Thread-safety: all access to the shared in-memory DuckDB connection is
    serialised with a threading.Lock so that concurrent FastAPI requests
    (which share this module-level singleton) cannot corrupt each other.
    """

    FORBIDDEN_KEYWORDS = [
        "DROP", "DELETE", "UPDATE", "INSERT", "ALTER",
        "ATTACH", "DETACH", "INSTALL", "LOAD", "COPY",
        "CREATE", "TRUNCATE", "EXPORT"
    ]

    def __init__(self):
        # Create an in-memory session
        self._con = duckdb.connect(database=":memory:")
        self._con.execute("SET memory_limit = '2GB';")
        self._con.execute("SET threads = 4;")
        self._lock = threading.Lock()

    def validate_query_safety(self, sql: str) -> None:
        """Ensures the SQL is purely read-only and contains no destructive statements."""
        clean_sql = re.sub(r"--.*?\n", "", sql)
        clean_sql = re.sub(r"/\*.*?\*/", "", clean_sql, flags=re.DOTALL)
        tokens = re.findall(r"\b[A-Za-z]+\b", clean_sql)
        upper_tokens = [t.upper() for t in tokens]

        for forbidden in self.FORBIDDEN_KEYWORDS:
            if forbidden in upper_tokens:
                raise DuckDBQueryError(f"Forbidden SQL keyword detected: '{forbidden}'. Queries must be read-only.")

    def execute_query(
        self,
        sql: str,
        parquet_path: str,
        table_name: str = "dataset"
    ) -> Tuple[List[Dict[str, Any]], float]:
        """
        Executes a SQL query against the target Parquet file.
        Replaces 'dataset' or references with the read_parquet() call.
        Returns (rows, execution_time_ms).
        """
        self.validate_query_safety(sql)

        normalized_path = Path(parquet_path).as_posix()
        parquet_source = f"read_parquet('{normalized_path}')"

        pattern = rf"\b{re.escape(table_name)}\b"
        executable_sql = re.sub(pattern, parquet_source, sql, flags=re.IGNORECASE)

        start = time.perf_counter()
        try:
            with self._lock:
                rel = self._con.sql(executable_sql)
                if rel is None:
                    return [], 0.0

                columns = list(rel.columns)
                raw_tuples = rel.fetchall()

            rows = [dict(zip(columns, r)) for r in raw_tuples]
            execution_time_ms = (time.perf_counter() - start) * 1000.0
            return rows, round(execution_time_ms, 2)
        except DuckDBQueryError:
            raise
        except Exception as e:
            raise DuckDBQueryError(f"DuckDB Query Failed: {str(e)}") from e

    def get_preview(
        self,
        parquet_path: str,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[List[str], List[Dict[str, Any]], int]:
        """Fetches preview rows and columns directly from the Parquet file."""
        normalized_path = Path(parquet_path).as_posix()
        with self._lock:
            count_rows = self._con.execute(
                f"SELECT COUNT(*) FROM read_parquet('{normalized_path}');"
            ).fetchall()
            total_rows = count_rows[0][0] if count_rows else 0

            sql = f"SELECT * FROM read_parquet('{normalized_path}') LIMIT {limit} OFFSET {offset};"
            rel = self._con.sql(sql)
            columns = list(rel.columns)
            raw_tuples = rel.fetchall()

        rows = [dict(zip(columns, r)) for r in raw_tuples]
        return columns, rows, total_rows


duckdb_client = DuckDBClient()
