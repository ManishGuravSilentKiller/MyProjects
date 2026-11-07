import pytest
from app.engine.lever_playbook import lever_playbook, PrescriptiveAction
from app.engine.spend_tools import PriceDispersionResult, TailSpendResult, ContractLeakageResult, SpendOverviewResult


def test_lever_playbook_evaluation():
    dispersion = PriceDispersionResult(
        items_analyzed_count=3,
        high_dispersion_items_count=2,
        total_harmonization_opportunity=50000.0,
        top_dispersed_items=[
            {
                "item_id": "SKU-SSD",
                "supplier_count": 3,
                "total_spend": 120000.0,
                "min_price": 95.0,
                "max_harmonization_opportunity": 35000.0
            }
        ]
    )

    tail = TailSpendResult(
        total_spend=500000.0,
        tail_spend=100000.0,
        tail_spend_pct=20.0,
        total_suppliers=50,
        tail_suppliers_count=35,
        tail_suppliers_pct=70.0
    )

    overview = SpendOverviewResult(total_spend=1000000.0)

    result = lever_playbook.evaluate_playbook(
        price_dispersion=dispersion,
        tail_spend=tail,
        overview=overview
    )

    assert result.total_addressable_spend > 0
    assert result.total_expected_savings > 0
    assert len(result.actions) >= 2
    # Verify impact rank order
    assert result.actions[0].impact_rank == 1
    assert result.actions[0].expected_savings >= result.actions[1].expected_savings
    # Check savings range bounds
    act = result.actions[0]
    assert act.savings_range.conservative < act.savings_range.realistic < act.savings_range.aggressive
