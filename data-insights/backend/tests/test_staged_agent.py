import pytest
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

from app.agent.deep_agent import deep_data_agent


@pytest.fixture
def agent_test_parquet():
    with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    data = {
        "invoice_id": [f"INV-{i:04d}" for i in range(1, 11)],
        "spend_amount": [10000.0, 15000.0, 8000.0, 12000.0, 5000.0, 13000.0, 18000.0, 9500.0, 14000.0, 6000.0],
        "quantity": [100, 150, 80, 100, 50, 100, 150, 95, 100, 50],
        "unit_price": [100.0, 100.0, 100.0, 120.0, 100.0, 130.0, 120.0, 100.0, 140.0, 120.0],
        "po_date": [
            "2024-01-05", "2024-01-10", "2024-01-15", "2024-01-20", "2024-01-25",
            "2024-02-05", "2024-02-10", "2024-02-15", "2024-02-20", "2024-02-25"
        ],
        "supplier": ["Vendor Alpha", "Vendor Beta", "Vendor Alpha", "Vendor Gamma", "Vendor Delta"] * 2,
        "category": ["IT Hardware", "Telecom", "IT Hardware", "Office Supplies", "Office Supplies"] * 2,
        "item_id": ["SKU-SSD", "SKU-RAM", "SKU-SSD", "SKU-CHAIR", "SKU-DESK"] * 2,
        "is_contracted": [True, False, True, True, False] * 2
    }

    table = pa.Table.from_pydict(data)
    pq.write_table(table, tmp_path)

    yield str(tmp_path)

    tmp_path.unlink(missing_ok=True)


def test_agent_execute_pipeline_3layer(agent_test_parquet):
    columns_meta = [
        {"name": "spend_amount", "data_type": "DOUBLE"},
        {"name": "quantity", "data_type": "BIGINT"},
        {"name": "unit_price", "data_type": "DOUBLE"},
        {"name": "po_date", "data_type": "DATE"},
        {"name": "supplier", "data_type": "VARCHAR"},
        {"name": "category", "data_type": "VARCHAR"},
        {"name": "item_id", "data_type": "VARCHAR"}
    ]
    mapping = {
        "spend_amount": {"column_name": "spend_amount"},
        "quantity": {"column_name": "quantity"},
        "unit_price": {"column_name": "unit_price"},
        "po_date": {"column_name": "po_date"},
        "supplier": {"column_name": "supplier"},
        "category": {"column_name": "category"},
        "item": {"column_name": "item_id"}
    }

    res, events = deep_data_agent.execute_analysis_pipeline(
        dataset_id="test-ds-1",
        parquet_path=agent_test_parquet,
        user_prompt="Why did spend increase last quarter and what can we do to reduce costs?",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    assert res.status == "success"
    # Descriptive Layer
    assert res.descriptive is not None
    assert len(res.descriptive.kpi_metrics) >= 3
    assert res.descriptive.chart is not None

    # Diagnostic Layer
    assert res.diagnostic is not None
    assert res.diagnostic.reconciliation["is_balanced"] is True
    assert res.diagnostic.waterfall_chart is not None

    # Prescriptive Layer
    assert res.prescriptive is not None
    assert res.prescriptive.total_expected_savings > 0
    assert len(res.prescriptive.actions) >= 1
    assert res.prescriptive.actions[0]["savings_range"]["conservative"] > 0

    # Evidence Grounding
    assert len(res.evidence_queries) >= 2

    # Events Verification for SSE Streaming
    stages = [e["data"].get("stage") for e in events if e.get("event") == "stage_start"]
    assert "RESOLVING_CONTEXT" in stages
    assert "PLANNING" in stages
    assert "EXECUTING_TOOLS" in stages
    assert "VALIDATING" in stages
    assert "COMPOSING" in stages

    final_event = next(e for e in events if e.get("event") == "final_result")
    assert final_event["data"]["status"] == "success"
    assert "descriptive" in final_event["data"]
    assert "diagnostic" in final_event["data"]
    assert "prescriptive" in final_event["data"]
