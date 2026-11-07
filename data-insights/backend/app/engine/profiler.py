from typing import Dict, Any, List
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime, time
import threading
import duckdb
from app.schemas.dataset import ColumnMetadata


def _make_json_safe(obj: Any) -> Any:
    """
    Recursively converts DuckDB result values to JSON-serializable Python types.
    DuckDB SUMMARIZE and sample queries can return Decimal, date, datetime,
    time, bytes, and other non-serializable types that PostgreSQL JSONB rejects.
    """
    if isinstance(obj, dict):
        return {k: _make_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_make_json_safe(v) for v in obj]
    if isinstance(obj, Decimal):
        # Preserve precision as a float; use str if precision matters to callers
        return float(obj)
    if isinstance(obj, (datetime,)):
        return obj.isoformat()
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, time):
        return obj.isoformat()
    if isinstance(obj, bytes):
        return obj.hex()
    # Leave str, int, float, bool, None unchanged
    return obj


class DatasetProfiler:
    """Profiles datasets using DuckDB analytical functions.

    Thread-safety: all access to the shared in-memory DuckDB connection is
    serialised with a threading.Lock so that concurrent upload requests
    cannot corrupt each other.
    """

    def __init__(self):
        self._con = duckdb.connect(database=":memory:")
        self._lock = threading.Lock()

    def profile_parquet(self, parquet_path: str) -> Dict[str, Any]:
        """
        Profiles the parquet file and extracts column metadata and summary statistics.
        """
        normalized_path = Path(parquet_path).as_posix()
        source = f"read_parquet('{normalized_path}')"

        with self._lock:
            # 1. Total row count
            count_rows = self._con.execute(f"SELECT COUNT(*) FROM {source};").fetchall()
            row_count = count_rows[0][0] if count_rows else 0

            # 2. Schema introspection via DESCRIBE
            describe_rows = self._con.execute(f"DESCRIBE SELECT * FROM {source};").fetchall()
            columns_meta: List[ColumnMetadata] = []

            for row in describe_rows:
                col_name = str(row[0])
                col_type = str(row[1])

                # Sample null count & distinct count
                stats_query = f"""
                    SELECT 
                        COUNT(*) - COUNT("{col_name}") as null_cnt,
                        COUNT(DISTINCT "{col_name}") as unique_cnt
                    FROM {source};
                """
                try:
                    stat_row = self._con.execute(stats_query).fetchall()
                    null_cnt = stat_row[0][0] if stat_row else 0
                    unique_cnt = stat_row[0][1] if stat_row else 0
                except Exception:
                    null_cnt, unique_cnt = 0, 0

                # Sample values (up to 5 distinct non-null)
                try:
                    sample_query = f"""
                        SELECT DISTINCT "{col_name}"
                        FROM {source}
                        WHERE "{col_name}" IS NOT NULL
                        LIMIT 5;
                    """
                    samples = [_make_json_safe(r[0]) for r in self._con.execute(sample_query).fetchall()]
                except Exception:
                    samples = []

                columns_meta.append(
                    ColumnMetadata(
                        name=col_name,
                        data_type=col_type,
                        null_count=null_cnt,
                        unique_count=unique_cnt,
                        sample_values=samples
                    )
                )

            # 3. Comprehensive statistical summary via SUMMARIZE
            summary_stats: List[Dict[str, Any]] = []
            try:
                summarize_rel = self._con.sql(f"SUMMARIZE SELECT * FROM {source};")
                cols = list(summarize_rel.columns)
                raw_tuples = summarize_rel.fetchall()
                summary_stats = _make_json_safe([dict(zip(cols, r)) for r in raw_tuples])
            except Exception:
                summary_stats = []

        return {
            "row_count": row_count,
            "column_count": len(columns_meta),
            "columns_metadata": _make_json_safe([c.model_dump() for c in columns_meta]),
            "summary_statistics": {"columns": summary_stats}
        }


dataset_profiler = DatasetProfiler()
