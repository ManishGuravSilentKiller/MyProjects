import pytest
from app.engine.spend_mapper import spend_schema_mapper


def test_auto_map_procurement_columns():
    columns = [
        {"name": "Invoice_Amount", "data_type": "DOUBLE", "sample_values": [1200.5, 3400.0]},
        {"name": "Vendor_Name", "data_type": "VARCHAR", "sample_values": ["Acme Corp", "TechSol"]},
        {"name": "Spend_Category", "data_type": "VARCHAR", "sample_values": ["IT Hardware", "Office"]},
        {"name": "PO_Date", "data_type": "DATE", "sample_values": ["2024-01-15", "2024-02-20"]},
        {"name": "Item_Code", "data_type": "VARCHAR", "sample_values": ["SKU-001", "SKU-002"]},
        {"name": "Billed_Qty", "data_type": "INTEGER", "sample_values": [10, 25]},
        {"name": "Unit_Price", "data_type": "DOUBLE", "sample_values": [120.0, 136.0]},
        {"name": "Is_Contracted", "data_type": "BOOLEAN", "sample_values": [True, False]},
        {"name": "Net_Terms", "data_type": "VARCHAR", "sample_values": ["NET 30", "NET 60"]}
    ]

    mapping = spend_schema_mapper.auto_map(columns)
    assert mapping["spend_amount"].column_name == "Invoice_Amount"
    assert mapping["supplier"].column_name == "Vendor_Name"
    assert mapping["category"].column_name == "Spend_Category"
    assert mapping["item"].column_name == "Item_Code"
    assert mapping["quantity"].column_name == "Billed_Qty"
    assert mapping["unit_price"].column_name == "Unit_Price"
    assert mapping["contract"].column_name == "Is_Contracted"
    assert mapping["payment_terms"].column_name == "Net_Terms"


def test_detect_capabilities():
    mock_mapping = {
        "spend_amount": {"column_name": "Invoice_Amount"},
        "supplier": {"column_name": "Vendor_Name"},
        "category": {"column_name": "Spend_Category"},
        "po_date": {"column_name": "PO_Date"},
        "item": {"column_name": "Item_Code"},
        "quantity": {"column_name": "Billed_Qty"},
        "unit_price": {"column_name": "Unit_Price"},
        "contract": {"column_name": "Is_Contracted"},
        "payment_terms": {"column_name": "Net_Terms"}
    }

    caps = spend_schema_mapper.detect_capabilities(mock_mapping)
    assert caps.has_spend is True
    assert caps.has_dates is True
    assert caps.has_pvm_capability is True
    assert caps.has_price_dispersion_capability is True
    assert caps.has_contract_leakage_capability is True
    assert caps.has_tail_spend_capability is True
    assert caps.has_duplicate_capability is True
