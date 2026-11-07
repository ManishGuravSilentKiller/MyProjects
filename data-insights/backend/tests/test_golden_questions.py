import pytest
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

from app.agent.deep_agent import deep_data_agent


@pytest.fixture(scope="module")
def procurement_fixture_parquet():
    with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    # 40 transaction rows spanning Q1 and Q2 across multiple suppliers and categories
    data = {
        "invoice_id": [f"INV-{i:04d}" for i in range(1, 41)],
        "spend_amount": [
            # Q1 (Jan/Feb/Mar): baseline ~300k
            15000.0, 12000.0, 18000.0, 9000.0, 25000.0, 11000.0, 14000.0, 8000.0,
            16000.0, 22000.0, 7500.0, 13000.0, 19000.0, 10500.0, 21000.0, 9500.0,
            17000.0, 12500.0, 20000.0, 8500.0,
            # Q2 (Apr/May/Jun): higher spend due to volume and price inflation ~420k
            22000.0, 18000.0, 24000.0, 14000.0, 32000.0, 16000.0, 21000.0, 12000.0,
            23000.0, 28000.0, 11500.0, 19000.0, 26000.0, 15500.0, 29000.0, 13500.0,
            25000.0, 17500.0, 27000.0, 12500.0
        ],
        "quantity": [
            # Q1
            100, 120, 150, 90, 200, 110, 140, 80,
            160, 220, 75, 130, 190, 105, 210, 95,
            170, 125, 200, 85,
            # Q2
            120, 150, 180, 110, 230, 130, 160, 100,
            180, 240, 95, 150, 210, 125, 230, 115,
            190, 145, 220, 105
        ],
        "unit_price": [
            # Q1
            150.0, 100.0, 120.0, 100.0, 125.0, 100.0, 100.0, 100.0,
            100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0,
            100.0, 100.0, 100.0, 100.0,
            # Q2 - noticeable price rises
            183.33, 120.0, 133.33, 127.27, 139.13, 123.08, 131.25, 120.0,
            127.78, 116.67, 121.05, 126.67, 123.81, 124.0, 126.09, 117.39,
            131.58, 120.69, 122.73, 119.05
        ],
        "po_date": [
            # Q1
            "2024-01-05", "2024-01-12", "2024-01-19", "2024-01-26",
            "2024-02-02", "2024-02-09", "2024-02-16", "2024-02-23",
            "2024-02-28", "2024-03-05", "2024-03-12", "2024-03-19",
            "2024-03-22", "2024-03-25", "2024-03-26", "2024-03-27",
            "2024-03-28", "2024-03-29", "2024-03-30", "2024-03-31",
            # Q2
            "2024-04-05", "2024-04-12", "2024-04-19", "2024-04-26",
            "2024-05-02", "2024-05-09", "2024-05-16", "2024-05-23",
            "2024-05-28", "2024-06-05", "2024-06-12", "2024-06-19",
            "2024-06-22", "2024-06-25", "2024-06-26", "2024-06-27",
            "2024-06-28", "2024-06-29", "2024-06-30", "2024-06-30"
        ],
        "supplier": [
            "Dell Technologies", "Cisco Systems", "Lenovo Enterprise", "OfficeDepot",
            "Dell Technologies", "HP Inc", "Cisco Systems", "OfficeDepot"
        ] * 5,
        "category": [
            "IT Hardware", "Networking", "IT Hardware", "Office Supplies",
            "IT Hardware", "IT Hardware", "Networking", "Office Supplies"
        ] * 5,
        "item_id": [
            "SKU-SERVER", "SKU-SWITCH", "SKU-SERVER", "SKU-PAPER",
            "SKU-SERVER", "SKU-LAPTOP", "SKU-ROUTER", "SKU-DESK"
        ] * 5,
        "is_contracted": [True, True, False, True, False, False, True, False] * 5
    }

    table = pa.Table.from_pydict(data)
    pq.write_table(table, tmp_path)

    yield str(tmp_path)

    tmp_path.unlink(missing_ok=True)


@pytest.fixture(scope="module")
def canonical_setup():
    columns_meta = [
        {"name": "invoice_id", "data_type": "VARCHAR"},
        {"name": "spend_amount", "data_type": "DOUBLE"},
        {"name": "quantity", "data_type": "BIGINT"},
        {"name": "unit_price", "data_type": "DOUBLE"},
        {"name": "po_date", "data_type": "DATE"},
        {"name": "supplier", "data_type": "VARCHAR"},
        {"name": "category", "data_type": "VARCHAR"},
        {"name": "item_id", "data_type": "VARCHAR"},
        {"name": "is_contracted", "data_type": "BOOLEAN"}
    ]
    mapping = {
        "spend_amount": {"column_name": "spend_amount"},
        "quantity": {"column_name": "quantity"},
        "unit_price": {"column_name": "unit_price"},
        "po_date": {"column_name": "po_date"},
        "supplier": {"column_name": "supplier"},
        "category": {"column_name": "category"},
        "item_id": {"column_name": "item_id"},
        "contract": {"column_name": "is_contracted"}
    }
    return columns_meta, mapping


def test_golden_question_why_spend_increased(procurement_fixture_parquet, canonical_setup):
    """Q1: Why did our spend increase last quarter and what can we do?"""
    columns_meta, mapping = canonical_setup
    resp, events = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="Why did our spend increase last quarter and what can we do?",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    # 1. Check response structure & 3 layers
    assert resp.descriptive is not None
    assert resp.diagnostic is not None
    assert resp.prescriptive is not None

    # 2. Descriptive verification
    assert resp.descriptive.kpi_metrics
    total_spend_kpi = next((k for k in resp.descriptive.kpi_metrics if k.label == "Total Spend"), None)
    assert total_spend_kpi is not None
    assert total_spend_kpi.value != ""

    # 3. Diagnostic verification (PVM decomposition was executed)
    assert resp.diagnostic.root_cause_breakdown is not None
    assert len(resp.diagnostic.root_cause_breakdown) > 0
    pvm_rc = next((rc for rc in resp.diagnostic.root_cause_breakdown if "Price Variance" in rc), None)
    assert pvm_rc is not None

    # 4. Prescriptive verification (Actionable levers generated)
    assert resp.prescriptive.total_addressable_spend > 0
    assert resp.prescriptive.total_expected_savings >= 0
    assert len(resp.prescriptive.actions) > 0
    top_action = resp.prescriptive.actions[0]
    assert top_action["action_id"]
    assert top_action["lever_id"]
    assert (
        top_action["savings_range"]["conservative"]
        <= top_action["savings_range"]["realistic"]
        <= top_action["savings_range"]["aggressive"]
    )
    assert top_action["effort_tier"] in ("LOW", "MEDIUM", "HIGH")

    # 5. Evidence grounding check
    assert len(resp.evidence_queries) >= 3
    for ev in resp.evidence_queries:
        assert ev.evidence_id
        assert ev.sql_executed.strip().upper().startswith(("SELECT", "WITH"))
        assert ev.duration_ms >= 0

    # 6. SSE stream events check
    event_names = [e["event"] for e in events]
    assert "stage_start" in event_names
    assert "tool_start" in event_names
    assert "final_result" in event_names


def test_golden_question_pareto_suppliers(procurement_fixture_parquet, canonical_setup):
    """Q2: Show top suppliers and 80/20 Pareto breakdown"""
    columns_meta, mapping = canonical_setup
    resp, _ = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="Show top suppliers and 80/20 Pareto breakdown",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    assert resp.descriptive is not None
    assert resp.diagnostic is not None
    # Verify Pareto Class A suppliers identified
    pareto_rc = next((rc for rc in resp.diagnostic.root_cause_breakdown if "Pareto Concentration" in rc), None)
    assert pareto_rc is not None
    assert "Class A" in pareto_rc


def test_golden_question_price_variance(procurement_fixture_parquet, canonical_setup):
    """Q3: Where are we buying the same item at different prices?"""
    columns_meta, mapping = canonical_setup
    resp, _ = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="Where are we buying the same item at different prices?",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    assert resp.prescriptive is not None
    # Price harmonization lever (LEV-01) should be evaluated
    harm_action = next((a for a in resp.prescriptive.actions if a["lever_id"] == "LEV-01"), None)
    assert harm_action is not None
    assert harm_action["expected_savings"] > 0
    assert harm_action["suggested_owner"] in ("Category Manager", "Sourcing Manager", "Category Sourcing Specialist")


def test_golden_question_contract_leakage(procurement_fixture_parquet, canonical_setup):
    """Q4: How much spend is off-contract and what is the leakage?"""
    columns_meta, mapping = canonical_setup
    resp, _ = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="How much spend is off-contract and what is the leakage?",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    # Shift to contract lever (LEV-03) should be triggered because is_contracted has False values
    contract_action = next((a for a in resp.prescriptive.actions if a["lever_id"] == "LEV-03"), None)
    assert contract_action is not None
    assert contract_action["expected_savings"] > 0


def test_golden_question_direct_descriptive_spend_in_year(procurement_fixture_parquet, canonical_setup):
    """Q5: Direct descriptive query ('What is spend in 2024?') must not generate unprompted diagnostic or prescriptive layers."""
    columns_meta, mapping = canonical_setup
    resp, events = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="What is spend in 2024?",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    # Descriptive layer is populated with focused monthly trend chart
    assert resp.descriptive is not None
    assert resp.descriptive.chart is not None
    assert resp.descriptive.chart.chart_type == "line"
    assert resp.descriptive.chart.title == "Monthly Spend Trend (2024)"
    assert len(resp.descriptive.kpi_metrics) >= 4

    # Diagnostic and Prescriptive layers MUST be None (no unprompted insights)
    assert resp.diagnostic is None
    assert resp.prescriptive is None

    # Only spend_overview tool should have executed
    assert len(resp.evidence_queries) == 1
    assert resp.evidence_queries[0].tool_called == "get_spend_overview"
    assert "2024" in resp.evidence_queries[0].sql_executed


def test_golden_question_direct_supplier_intent(procurement_fixture_parquet, canonical_setup):
    """Q6: Direct supplier query ('Show top suppliers') surfaces supplier chart without unprompted layers."""
    columns_meta, mapping = canonical_setup
    resp, _ = deep_data_agent.execute_analysis_pipeline(
        dataset_id="ds-procure-001",
        parquet_path=procurement_fixture_parquet,
        user_prompt="Show top suppliers",
        columns_metadata=columns_meta,
        canonical_mapping=mapping,
        base_currency="INR"
    )

    assert resp.descriptive is not None
    assert resp.descriptive.chart is not None
    assert resp.descriptive.chart.title == "Top Suppliers by Spend"
    assert resp.diagnostic is None
    assert resp.prescriptive is None
