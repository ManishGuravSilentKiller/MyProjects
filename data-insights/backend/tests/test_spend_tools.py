import pytest
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

from app.engine.spend_tools import spend_tools


@pytest.fixture(scope="module")
def sample_spend_parquet():
    """Generates a realistic line-item procurement dataset with 2 periods, variance, and dispersion."""
    with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    data = {
        "invoice_id": [f"INV-{i:04d}" for i in range(1, 13)],
        "spend_amount": [
            10000.0, 12000.0, 5000.0, 8000.0, 3000.0, 10000.0,  # Period 0 (2024-01)
            14000.0, 15000.0, 5500.0, 9500.0, 4000.0, 10000.0   # Period 1 (2024-02)
        ],
        "quantity": [
            100, 100, 50, 80, 30, 100,
            100, 100, 50, 95, 40, 100
        ],
        "unit_price": [
            100.0, 120.0, 100.0, 100.0, 100.0, 100.0,
            140.0, 150.0, 110.0, 100.0, 100.0, 100.0
        ],
        "po_date": [
            "2024-01-05", "2024-01-10", "2024-01-12", "2024-01-15", "2024-01-20", "2024-01-22",
            "2024-02-05", "2024-02-10", "2024-02-12", "2024-02-15", "2024-02-20", "2024-02-25"
        ],
        "supplier": [
            "Vendor Alpha", "Vendor Beta", "Vendor Alpha", "Vendor Gamma", "Vendor Delta", "Vendor Beta",
            "Vendor Alpha", "Vendor Beta", "Vendor Alpha", "Vendor Gamma", "Vendor Delta", "Vendor Beta"
        ],
        "category": [
            "IT Hardware", "IT Hardware", "Office Supplies", "Telecom", "Office Supplies", "IT Hardware",
            "IT Hardware", "IT Hardware", "Office Supplies", "Telecom", "Office Supplies", "IT Hardware"
        ],
        "item_id": [
            "SKU-SSD", "SKU-RAM", "SKU-PAPER", "SKU-PHONE", "SKU-DESK", "SKU-SSD",
            "SKU-SSD", "SKU-RAM", "SKU-PAPER", "SKU-PHONE", "SKU-DESK", "SKU-SSD"
        ],
        "is_contracted": [
            True, False, True, True, False, True,
            True, False, True, True, False, True
        ]
    }

    table = pa.Table.from_pydict(data)
    pq.write_table(table, tmp_path)

    yield str(tmp_path)

    tmp_path.unlink(missing_ok=True)


def test_spend_overview(sample_spend_parquet):
    mapping = {
        "spend_amount": "spend_amount",
        "supplier": "supplier",
        "category": "category",
        "po_date": "po_date"
    }
    res = spend_tools.get_spend_overview(sample_spend_parquet, mapping)
    assert res.total_spend == 106000.0
    assert res.transaction_count == 12
    assert res.supplier_count == 4
    assert res.category_count == 3
    assert len(res.spend_by_category) >= 2


def test_pareto_abc(sample_spend_parquet):
    mapping = {"spend_amount": "spend_amount", "supplier": "supplier"}
    res = spend_tools.get_pareto_abc(sample_spend_parquet, mapping, dimension="supplier")
    assert res.tier_summary["total_entities"] == 4
    assert res.tier_summary["tier_A"]["count"] >= 1
    assert len(res.ranked_entities) == 4


def test_tail_spend(sample_spend_parquet):
    mapping = {"spend_amount": "spend_amount", "supplier": "supplier"}
    res = spend_tools.get_tail_spend(sample_spend_parquet, mapping, tail_threshold_pct=25.0)
    assert res.total_suppliers == 4
    assert res.tail_spend >= 0.0


def test_pvm_decomposition_reconciliation(sample_spend_parquet):
    mapping = {
        "spend_amount": "spend_amount",
        "quantity": "quantity",
        "unit_price": "unit_price",
        "item": "item_id",
        "po_date": "po_date"
    }
    res = spend_tools.get_pvm_decomposition(
        sample_spend_parquet,
        mapping,
        prior_period="2024-01",
        curr_period="2024-02"
    )

    assert res.prior_period_spend == 48000.0
    assert res.current_period_spend == 58000.0
    assert res.total_variance == 10000.0
    # Reconciliation formula verification: delta_spend == price_effect + volume_effect + mix_effect
    assert res.reconciliation_check_pass is True
    assert abs(res.unexplained_residual) <= 0.01
    assert res.price_effect > 0


def test_price_dispersion(sample_spend_parquet):
    mapping = {
        "item": "item_id",
        "supplier": "supplier",
        "unit_price": "unit_price",
        "quantity": "quantity",
        "spend_amount": "spend_amount"
    }
    res = spend_tools.get_price_dispersion(sample_spend_parquet, mapping, cv_threshold=5.0)
    assert res.high_dispersion_items_count >= 1
    assert res.total_harmonization_opportunity >= 0.0


def test_contract_leakage(sample_spend_parquet):
    mapping = {
        "supplier": "supplier",
        "spend_amount": "spend_amount",
        "contract": "is_contracted"
    }
    res = spend_tools.get_contract_leakage(sample_spend_parquet, mapping)
    assert res.total_spend == 106000.0
    assert res.contract_compliance_rate_pct > 0
