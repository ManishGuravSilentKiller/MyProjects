import pytest
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from app.engine.duckdb_client import DuckDBClient, DuckDBQueryError


@pytest.fixture
def sample_parquet(tmp_path: Path) -> Path:
    """Creates a temporary sample parquet file for analytical testing."""
    file_path = tmp_path / "sample.parquet"
    data = {
        "category": ["Electronics", "Clothing", "Electronics", "Groceries", "Clothing"],
        "revenue": [150.0, 75.5, 300.0, 45.2, 120.0],
        "quantity": [2, 1, 4, 3, 2]
    }
    table = pa.Table.from_pydict(data)
    pq.write_table(table, file_path)
    return file_path


def test_duckdb_execute_safe_query(sample_parquet: Path):
    client = DuckDBClient()
    sql = 'SELECT category, SUM(revenue) as total_rev FROM dataset GROUP BY category ORDER BY total_rev DESC;'
    rows, exec_time = client.execute_query(sql, str(sample_parquet))

    assert len(rows) == 3
    assert rows[0]["category"] == "Electronics"
    assert rows[0]["total_rev"] == 450.0
    assert exec_time >= 0.0


def test_duckdb_forbidden_keyword_blocked(sample_parquet: Path):
    client = DuckDBClient()
    destructive_sql = "DROP TABLE dataset;"
    with pytest.raises(DuckDBQueryError) as exc_info:
        client.execute_query(destructive_sql, str(sample_parquet))
    assert "Forbidden SQL keyword detected" in str(exc_info.value)


def test_duckdb_get_preview(sample_parquet: Path):
    client = DuckDBClient()
    cols, rows, total = client.get_preview(str(sample_parquet), limit=3, offset=0)
    assert total == 5
    assert len(rows) == 3
    assert cols == ["category", "revenue", "quantity"]
