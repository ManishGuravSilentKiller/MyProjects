import duckdb


def test_health_components():
    # Check DuckDB in-process engine
    res = duckdb.execute("SELECT 1;").fetchone()
    assert res == (1,)



