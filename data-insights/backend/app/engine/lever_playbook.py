import uuid
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class SavingsRange(BaseModel):
    conservative: float
    realistic: float
    aggressive: float


class PrescriptiveAction(BaseModel):
    action_id: str
    lever_id: str
    title: str
    category: Optional[str] = None
    supplier_id: Optional[str] = None
    impact_rank: int = 1
    addressable_spend: float = 0.0
    expected_savings: float = 0.0
    savings_range: SavingsRange
    confidence_score: float = 0.8
    effort_tier: str = "MEDIUM"  # "LOW", "MEDIUM", "HIGH"
    suggested_owner: str = "Sourcing Manager"
    causality_caveat: str = ""
    kpi_to_monitor: str = ""
    action_details: Dict[str, Any] = Field(default_factory=dict)


class RiskComplianceFinding(BaseModel):
    finding_id: str
    type: str  # "DUPLICATE_INVOICE_CANDIDATE", "CONTRACT_LEAKAGE", "SPLIT_PO"
    severity: str = "HIGH"  # "LOW", "MEDIUM", "HIGH"
    description: str
    recovery_potential: float = 0.0
    line_identifiers: List[str] = Field(default_factory=list)


class PlaybookEvaluationResult(BaseModel):
    total_addressable_spend: float = 0.0
    total_expected_savings: float = 0.0
    actions: List[PrescriptiveAction] = Field(default_factory=list)
    risk_compliance_findings: List[RiskComplianceFinding] = Field(default_factory=list)


class LeverPlaybookEngine:
    """Evaluates deterministic spend analytical metrics against parameterized procurement levers."""

    def evaluate_playbook(
        self,
        price_dispersion: Optional[Any] = None,
        tail_spend: Optional[Any] = None,
        contract_leakage: Optional[Any] = None,
        duplicates: Optional[Any] = None,
        overview: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> PlaybookEvaluationResult:
        actions: List[PrescriptiveAction] = []
        findings: List[RiskComplianceFinding] = []

        cfg = config or {}
        wacc_rate = float(cfg.get("wacc_rate", 0.095))  # 9.5% default WACC
        rebate_rate = float(cfg.get("consolidation_rebate_rate", 0.06))  # 6%

        # 1. LEV-01: Price Harmonization from Price Dispersion
        if price_dispersion and getattr(price_dispersion, "top_dispersed_items", None):
            top_items = price_dispersion.top_dispersed_items
            for idx, item in enumerate(top_items[:5]):
                opp = float(item.get("max_harmonization_opportunity", 0.0))
                spend = float(item.get("total_spend", 0.0))
                if opp > 10000:
                    actions.append(
                        PrescriptiveAction(
                            action_id=f"act-{uuid.uuid4().hex[:8]}",
                            lever_id="LEV-01",
                            title=f"Harmonize Pricing for '{item.get('item_id', 'Item')}' to Lowest Benchmark",
                            category=None,
                            supplier_id=None,
                            impact_rank=1,
                            addressable_spend=round(spend, 2),
                            expected_savings=round(opp * 0.65, 2),
                            savings_range=SavingsRange(
                                conservative=round(opp * 0.40, 2),
                                realistic=round(opp * 0.65, 2),
                                aggressive=round(opp * 0.85, 2)
                            ),
                            confidence_score=0.88,
                            effort_tier="LOW" if int(item.get("supplier_count", 0)) <= 3 else "MEDIUM",
                            suggested_owner="Category Sourcing Specialist",
                            causality_caveat=f"Assumes lower price tier of {item.get('min_price')} can be scaled without supplier minimum quantity penalty.",
                            kpi_to_monitor=f"Unit Price Variance for {item.get('item_id')} (Target CV < 5%)",
                            action_details=item
                        )
                    )

        # 2. LEV-02: Supplier Consolidation from Tail Spend
        if tail_spend and getattr(tail_spend, "tail_spend", 0.0) > 50000:
            tail_s = float(tail_spend.tail_spend)
            expected_s = tail_s * rebate_rate * 0.50
            actions.append(
                PrescriptiveAction(
                    action_id=f"act-{uuid.uuid4().hex[:8]}",
                    lever_id="LEV-02",
                    title="Consolidate Tail Spend with Core Strategic Suppliers",
                    category=None,
                    supplier_id=None,
                    impact_rank=2,
                    addressable_spend=round(tail_s, 2),
                    expected_savings=round(expected_s, 2),
                    savings_range=SavingsRange(
                        conservative=round(tail_s * rebate_rate * 0.30, 2),
                        realistic=round(expected_s, 2),
                        aggressive=round(tail_s * rebate_rate * 0.70, 2)
                    ),
                    confidence_score=0.82,
                    effort_tier="MEDIUM",
                    suggested_owner="Strategic Sourcing Lead",
                    causality_caveat="Assumes tail suppliers provide standard substitutable commodities or services.",
                    kpi_to_monitor="Tail Spend Share (% of spend in bottom 20% suppliers)",
                    action_details={
                        "tail_suppliers_count": tail_spend.tail_suppliers_count,
                        "tail_spend_pct": tail_spend.tail_spend_pct
                    }
                )
            )

        # 3. LEV-03: Contract Leakage Elimination
        if contract_leakage and getattr(contract_leakage, "leakage_spend_with_contracted_suppliers", 0.0) > 10000:
            leak_s = float(contract_leakage.leakage_spend_with_contracted_suppliers)
            opp_s = leak_s * 0.12  # Estimated 12% off-contract premium
            actions.append(
                PrescriptiveAction(
                    action_id=f"act-{uuid.uuid4().hex[:8]}",
                    lever_id="LEV-03",
                    title="Mandate Catalog Requisitions to Eliminate Contract Leakage",
                    category=None,
                    supplier_id=None,
                    impact_rank=2,
                    addressable_spend=round(leak_s, 2),
                    expected_savings=round(opp_s * 0.85, 2),
                    savings_range=SavingsRange(
                        conservative=round(opp_s * 0.70, 2),
                        realistic=round(opp_s * 0.85, 2),
                        aggressive=round(opp_s * 0.95, 2)
                    ),
                    confidence_score=0.92,
                    effort_tier="LOW",
                    suggested_owner="Procurement Operations",
                    causality_caveat="Enforcing procurement portal lockouts will redirect orders to contracted items.",
                    kpi_to_monitor="Spend Under Contract (% of Total Spend)",
                    action_details={"top_leakage_suppliers": getattr(contract_leakage, "top_leakage_suppliers", [])}
                )
            )

        # 4. LEV-04: Payment Terms Working Capital Optimization
        if overview and getattr(overview, "total_spend", 0.0) > 100000:
            tot_s = float(overview.total_spend)
            # Estimate 15 day terms extension benefit (e.g. from Net 30 to Net 45)
            wc_gain = tot_s * (15.0 / 365.0) * wacc_rate
            actions.append(
                PrescriptiveAction(
                    action_id=f"act-{uuid.uuid4().hex[:8]}",
                    lever_id="LEV-04",
                    title="Standardize Vendor Payment Terms to Net 60 Days",
                    category=None,
                    supplier_id=None,
                    impact_rank=3,
                    addressable_spend=round(tot_s, 2),
                    expected_savings=round(wc_gain * 0.75, 2),
                    savings_range=SavingsRange(
                        conservative=round(wc_gain * 0.50, 2),
                        realistic=round(wc_gain * 0.75, 2),
                        aggressive=round(wc_gain * 0.90, 2)
                    ),
                    confidence_score=0.85,
                    effort_tier="MEDIUM",
                    suggested_owner="Treasury & Accounts Payable Lead",
                    causality_caveat="Requires supplier contract amendments upon renewal.",
                    kpi_to_monitor="Days Payable Outstanding (DPO)",
                    action_details={"wacc_rate": wacc_rate}
                )
            )

        # 5. Risk & Compliance: Duplicate Invoices
        if duplicates and getattr(duplicates, "candidate_pairs", None):
            pairs = duplicates.candidate_pairs
            tot_risk = float(duplicates.total_duplicate_risk_amount)
            if tot_risk > 0:
                findings.append(
                    RiskComplianceFinding(
                        finding_id=f"find-{uuid.uuid4().hex[:8]}",
                        type="DUPLICATE_INVOICE_CANDIDATE",
                        severity="HIGH",
                        description=f"Identified {len(pairs)} candidate duplicate invoice disbursements totaling {tot_risk:,.2f} within a 7-day payment window.",
                        recovery_potential=round(tot_risk, 2),
                        line_identifiers=[f"{p.get('supplier')}:{p.get('amount')}" for p in pairs[:5]]
                    )
                )

        # Sort actions by expected savings descending and assign ranks
        actions.sort(key=lambda a: a.expected_savings, reverse=True)
        for i, a in enumerate(actions, 1):
            a.impact_rank = i

        tot_addr = sum(a.addressable_spend for a in actions)
        tot_exp = sum(a.expected_savings for a in actions)

        return PlaybookEvaluationResult(
            total_addressable_spend=round(tot_addr, 2),
            total_expected_savings=round(tot_exp, 2),
            actions=actions,
            risk_compliance_findings=findings
        )


lever_playbook = LeverPlaybookEngine()
