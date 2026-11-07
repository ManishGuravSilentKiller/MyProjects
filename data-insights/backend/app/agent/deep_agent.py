import re
import json
import time
import logging
from typing import Dict, Any, List, Optional, Tuple, AsyncGenerator
from pydantic import BaseModel, Field

from app.config import settings
from app.engine.spend_tools import spend_tools
from app.engine.lever_playbook import lever_playbook, PlaybookEvaluationResult
from app.engine.spend_mapper import spend_schema_mapper
from app.schemas.analysis import (
    QueryResponse,
    DescriptivePayload,
    DiagnosticPayload,
    PrescriptivePayload,
    KPIMetric,
    ChartSpec,
    EvidenceQuery
)

logger = logging.getLogger("data_insights.agent")
logger.setLevel(logging.INFO)


DATA_AGENT_SYSTEM_PROMPT = """
You are the Senior Enterprise Procurement & Spend Analytics Agent.
You operate as an auditable reasoning and interpretation engine.

STRICT OPERATING PRINCIPLES:
1. NEVER CALCULATE OR INVENT NUMBERS. Every metric, percentage, variance, and financial total MUST be extracted directly from the deterministic tool output payloads provided in the context.
2. THREE-LAYER MANDATE: Every response must deliver:
   - Descriptive: What happened (Spend volume, trajectory, ABC mix).
   - Diagnostic: Why it happened (PVM price/volume/mix decomposition, root causes).
   - Prescriptive: What to do (Prioritized, quantified lever actions with confidence and effort).
3. EVIDENCE GROUNDING: Every claim in your narrative must reference the tool output field from which it was derived.
4. SEPARATE VALUE CREATION FROM COMPLIANCE: Savings recommendations must never be mixed with fraud/audit/compliance findings (such as duplicate payments or split POs). Compliance findings go into risk_compliance_findings.
5. NO UNSUPPORTED CLAIMS: If a metric or causal relationship is not verified by data, explicitly state it as a hypothesis or causality caveat.
"""


class DeepDataAnalysisService:
    """Orchestrates staged procurement analytics execution with real-time SSE streaming."""

    def __init__(self):
        pass

    def _get_chat_model(self):
        if settings.GEMINI_API_KEY and settings.ENVIRONMENT.lower() not in ("test", "testing"):
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                return ChatGoogleGenerativeAI(
                    model=settings.LLM_MODEL,
                    google_api_key=settings.GEMINI_API_KEY,
                    temperature=0.2,
                    request_timeout=15.0
                )
            except Exception as e:
                logger.warning(f"Could not initialize ChatGoogleGenerativeAI: {e}")
        return None

    def _format_currency(self, val: float, currency: str = "INR") -> str:
        curr_symbol = "₹" if currency == "INR" else ("$" if currency == "USD" else "€")
        if currency == "INR":
            abs_v = abs(val)
            if abs_v >= 10000000:
                s = f"{val / 10000000:.2f} Cr"
            elif abs_v >= 100000:
                s = f"{val / 100000:.2f} Lakhs"
            else:
                s = f"{val:,.2f}"
            return f"{curr_symbol}{s}"
        else:
            abs_v = abs(val)
            if abs_v >= 1000000:
                return f"{curr_symbol}{val / 1000000:.2f}M"
            elif abs_v >= 1000:
                return f"{curr_symbol}{val / 1000:.2f}K"
            return f"{curr_symbol}{val:,.2f}"

    def execute_analysis_pipeline(
        self,
        dataset_id: str,
        parquet_path: str,
        user_prompt: str,
        columns_metadata: List[Dict[str, Any]],
        canonical_mapping: Dict[str, Any],
        base_currency: str = "INR",
        active_filters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None
    ) -> Tuple[QueryResponse, List[Dict[str, Any]]]:
        """
        Executes the staged 4-layer procurement pipeline deterministically.
        Returns (QueryResponse, list_of_lifecycle_events_for_streaming).
        """
        start_time = time.perf_counter()
        query_id = f"q-{int(start_time * 1000)}"
        events: List[Dict[str, Any]] = []

        # Stage 0: Context Resolution
        events.append({
            "event": "stage_start",
            "data": {
                "stage": "RESOLVING_CONTEXT",
                "message": "Resolving session context, canonical role mappings & active filters..."
            }
        })

        # Sanitize mapping against stale or misassigned non-monetary columns
        effective_mapping = dict(canonical_mapping or {})

        curr_spend = None
        if isinstance(effective_mapping.get("spend_amount"), dict):
            curr_spend = effective_mapping["spend_amount"].get("column_name")
        elif isinstance(effective_mapping.get("spend_amount"), str):
            curr_spend = effective_mapping.get("spend_amount")

        is_invalid_spend = (
            not curr_spend
            or any(neg in curr_spend.lower() for neg in ["center", "centre", "code", "bucket", "status", "type"])
        )

        if (is_invalid_spend or not effective_mapping) and columns_metadata:
            fresh_map = spend_schema_mapper.auto_map(columns_metadata)
            for role, assign in fresh_map.items():
                if assign.column_name and (role not in effective_mapping or is_invalid_spend):
                    effective_mapping[role] = assign.model_dump()
        else:
            from app.engine.spend_tools import _resolve_col
            real_spend = _resolve_col(effective_mapping, "spend_amount")
            if real_spend:
                if isinstance(effective_mapping.get("spend_amount"), dict):
                    effective_mapping["spend_amount"]["column_name"] = real_spend
                else:
                    effective_mapping["spend_amount"] = {"column_name": real_spend}

        capabilities = spend_schema_mapper.detect_capabilities(effective_mapping)
        prompt_lower = user_prompt.lower()

        # Extract prompt-specified filters (e.g., target year)
        prompt_filters: Dict[str, Any] = {}
        target_year: Optional[str] = None
        year_match = re.search(r'\b(20\d\d|19\d\d)\b', user_prompt)
        if year_match:
            target_year = year_match.group(1)
            prompt_filters["year"] = target_year

        combined_filters = {**(active_filters or {}), **prompt_filters}

        # Stage 1: Planning & Capability Verification
        events.append({
            "event": "stage_start",
            "data": {
                "stage": "PLANNING",
                "message": "Classifying analytical intent and verifying dataset capabilities..."
            }
        })

        # Analytical Intent Classification
        wants_variance = any(w in prompt_lower for w in [
            "why", "variance", "pvm", "decomposition", "what drove", "driver", "root cause"
        ]) or (
            any(w in prompt_lower for w in ["increase", "decrease", "grew", "drop", "change"])
            and any(w in prompt_lower for w in ["why", "cause", "quarter", "month", "last", "prior"])
        )
        wants_dispersion = any(w in prompt_lower for w in [
            "different price", "price dispersion", "dispersion", "variance in price", "same item", "price difference", "harmoniz"
        ])
        wants_tail = any(w in prompt_lower for w in [
            "tail spend", "tail", "small supplier", "fragmentation", "supplier consolidation"
        ])
        wants_pareto = any(w in prompt_lower for w in [
            "pareto", "80/20", "abc analysis", "class a", "concentration"
        ])
        wants_duplicate = any(w in prompt_lower for w in [
            "duplicate", "fraud", "audit", "compliance", "anomaly", "risk"
        ])
        wants_contract = any(w in prompt_lower for w in [
            "off-contract", "contract leakage", "maverick", "non-contract", "leakage"
        ])

        # Prescriptive intent: Did user ask for recommendations, savings actions, or levers?
        wants_prescriptive = any(w in prompt_lower for w in [
            "what to do", "what can we do", "how to save", "how can we save", "savings", "action", "actions",
            "recommend", "recommendation", "recommendations", "lever", "levers", "playbook", "prescriptive",
            "reduce cost", "reduction", "opportunity", "opportunities", "optimize", "optimization", "insight", "insights"
        ]) or wants_dispersion or wants_contract

        # Diagnostic intent: Did user ask for root causes, variance breakdown, or Pareto distribution?
        wants_diagnostic = wants_variance or wants_pareto or any(w in prompt_lower for w in [
            "why", "root cause", "diagnostic", "driver", "drove", "decomposition"
        ])

        tools_to_run = ["spend_overview"]
        if wants_variance and capabilities.has_pvm_capability:
            tools_to_run.append("pvm_decomposition")
        if wants_dispersion and capabilities.has_price_dispersion_capability:
            tools_to_run.append("price_dispersion")
        if (wants_tail or (wants_prescriptive and not wants_dispersion and not wants_contract)) and capabilities.has_tail_spend_capability:
            tools_to_run.append("tail_spend")
        if (wants_pareto or (wants_prescriptive and not wants_dispersion and not wants_contract)) and capabilities.has_supplier:
            tools_to_run.append("pareto_abc")
        if wants_duplicate and capabilities.has_duplicate_capability:
            tools_to_run.append("duplicate_candidates")
        if wants_contract and capabilities.has_contract_leakage_capability:
            tools_to_run.append("contract_leakage")

        # Stage 2: Tool Execution
        events.append({
            "event": "stage_start",
            "data": {
                "stage": "EXECUTING_TOOLS",
                "message": f"Executing {len(tools_to_run)} analytical DuckDB tools against columnar Parquet..."
            }
        })

        evidence_queries: List[EvidenceQuery] = []
        pvm_res = None
        dispersion_res = None
        tail_res = None
        pareto_res = None
        dup_res = None
        leakage_res = None

        # Execute overview
        events.append({"event": "tool_start", "data": {"tool": "get_spend_overview", "message": "Computing spend totals & category mix..."}})
        overview_res = spend_tools.get_spend_overview(parquet_path, effective_mapping, combined_filters)
        evidence_queries.append(EvidenceQuery(
            evidence_id="ev-overview",
            tool_called="get_spend_overview",
            sql_executed=overview_res.sql_executed,
            duration_ms=overview_res.duration_ms
        ))
        events.append({"event": "tool_complete", "data": {"tool": "get_spend_overview", "duration_ms": overview_res.duration_ms, "status": "success"}})

        # Execute PVM if planned
        if "pvm_decomposition" in tools_to_run:
            events.append({"event": "tool_start", "data": {"tool": "get_pvm_decomposition", "message": "Decomposing Price, Volume, and Mix variance..."}})
            pvm_res = spend_tools.get_pvm_decomposition(parquet_path, effective_mapping)
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-pvm",
                tool_called="get_pvm_decomposition",
                sql_executed=pvm_res.sql_executed,
                duration_ms=pvm_res.duration_ms
            ))
            events.append({"event": "tool_complete", "data": {"tool": "get_pvm_decomposition", "duration_ms": pvm_res.duration_ms, "status": "success"}})

        # Execute Price Dispersion if planned
        if "price_dispersion" in tools_to_run:
            events.append({"event": "tool_start", "data": {"tool": "get_price_dispersion", "message": "Evaluating SKU price dispersion across suppliers..."}})
            dispersion_res = spend_tools.get_price_dispersion(parquet_path, effective_mapping)
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-dispersion",
                tool_called="get_price_dispersion",
                sql_executed=dispersion_res.sql_executed,
                duration_ms=dispersion_res.duration_ms
            ))
            events.append({"event": "tool_complete", "data": {"tool": "get_price_dispersion", "duration_ms": dispersion_res.duration_ms, "status": "success"}})

        # Execute Tail Spend if planned
        if "tail_spend" in tools_to_run:
            events.append({"event": "tool_start", "data": {"tool": "get_tail_spend", "message": "Identifying tail spend volume & supplier fragmentation..."}})
            tail_res = spend_tools.get_tail_spend(parquet_path, effective_mapping)
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-tail",
                tool_called="get_tail_spend",
                sql_executed=tail_res.sql_executed,
                duration_ms=tail_res.duration_ms
            ))
            events.append({"event": "tool_complete", "data": {"tool": "get_tail_spend", "duration_ms": tail_res.duration_ms, "status": "success"}})

        # Execute Pareto ABC
        if "pareto_abc" in tools_to_run:
            pareto_res = spend_tools.get_pareto_abc(parquet_path, effective_mapping, dimension="supplier")
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-pareto",
                tool_called="get_pareto_abc",
                sql_executed=pareto_res.sql_executed,
                duration_ms=pareto_res.duration_ms
            ))

        # Execute Duplicates if planned
        if "duplicate_candidates" in tools_to_run:
            dup_res = spend_tools.get_duplicate_candidates(parquet_path, effective_mapping)
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-duplicates",
                tool_called="get_duplicate_candidates",
                sql_executed=dup_res.sql_executed,
                duration_ms=dup_res.duration_ms
            ))

        # Execute Contract Leakage if planned
        if "contract_leakage" in tools_to_run:
            leakage_res = spend_tools.get_contract_leakage(parquet_path, effective_mapping)
            evidence_queries.append(EvidenceQuery(
                evidence_id="ev-leakage",
                tool_called="get_contract_leakage",
                sql_executed=leakage_res.sql_executed,
                duration_ms=leakage_res.duration_ms
            ))

        # Stage 3: Validation & Reconciliation
        events.append({
            "event": "stage_start",
            "data": {
                "stage": "VALIDATING",
                "message": "Validating mathematical balance and grounding numbers against evidence..."
            }
        })

        is_balanced = True
        delta_pvm = 0.0
        if pvm_res:
            is_balanced = pvm_res.reconciliation_check_pass
            delta_pvm = pvm_res.unexplained_residual

        events.append({
            "event": "validation",
            "data": {
                "is_balanced": is_balanced,
                "delta_pvm": delta_pvm,
                "message": "PVM balanced with 0.00 residual" if is_balanced else f"Unexplained residual: {delta_pvm}"
            }
        })

        # Evaluate Prescriptive Playbook ONLY if requested by user intent
        playbook_res: Optional[PlaybookEvaluationResult] = None
        if wants_prescriptive:
            playbook_res = lever_playbook.evaluate_playbook(
                price_dispersion=dispersion_res,
                tail_spend=tail_res,
                contract_leakage=leakage_res,
                duplicates=dup_res,
                overview=overview_res
            )

        # Stage 4: Composition of 3-Layer Payload
        events.append({
            "event": "stage_start",
            "data": {
                "stage": "COMPOSING",
                "message": "Synthesizing requested analytics layers & dynamic visualizations..."
            }
        })

        # Descriptive Layer
        time_qualifier = f"in {target_year} " if target_year else ""
        desc_summary = (
            f"Total spend {time_qualifier}is {self._format_currency(overview_res.total_spend, base_currency)} "
            f"across {overview_res.transaction_count:,} transactions and {overview_res.supplier_count:,} active suppliers. "
            f"Average transaction value is {self._format_currency(overview_res.avg_transaction_value, base_currency)}."
        )

        # Dynamic Chart Selection:
        # 1. Year or temporal question -> Monthly spend trend
        # 2. Supplier / vendor question -> Top suppliers
        # 3. Default / Category -> Spend by category
        has_time_context = bool(target_year) or any(w in prompt_lower for w in ["trend", "month", "monthly", "period", "timeline", "over time", "quarter"])
        has_supplier_intent = any(w in prompt_lower for w in ["supplier", "vendor", "who are", "top supplier", "top vendor"])

        if has_time_context and overview_res.spend_by_period:
            period_labels = [r.get("period", "") for r in overview_res.spend_by_period]
            period_values = [r.get("period_spend", 0.0) for r in overview_res.spend_by_period]
            chart_title = f"Monthly Spend Trend ({target_year})" if target_year else "Monthly Spend Trend"
            desc_chart = ChartSpec(
                chart_type="line",
                title=chart_title,
                description=f"Monthly spend distribution for {target_year or 'active period'}",
                x_axis={"type": "category", "data": period_labels},
                y_axis={"type": "value"},
                series=[{
                    "name": "Spend",
                    "type": "line",
                    "smooth": True,
                    "data": period_values,
                    "itemStyle": {"color": "#6366f1"},
                    "areaStyle": {"color": "rgba(99, 102, 241, 0.15)"}
                }],
                echarts_options={
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": "3%", "right": "4%", "bottom": "12%", "containLabel": True},
                    "xAxis": {"type": "category", "data": period_labels, "axisLabel": {"rotate": 25}},
                    "yAxis": {"type": "value"},
                    "series": [{
                        "name": "Spend",
                        "type": "line",
                        "smooth": True,
                        "data": period_values,
                        "itemStyle": {"color": "#6366f1"},
                        "areaStyle": {"color": "rgba(99, 102, 241, 0.15)"}
                    }]
                }
            )
        elif has_supplier_intent and overview_res.top_suppliers:
            supp_names = [r.get("supplier", "") for r in overview_res.top_suppliers[:10]]
            supp_values = [r.get("supplier_spend", 0.0) for r in overview_res.top_suppliers[:10]]
            desc_chart = ChartSpec(
                chart_type="bar",
                title="Top Suppliers by Spend",
                description="Top 10 suppliers by spend volume",
                x_axis={"type": "category", "data": supp_names},
                y_axis={"type": "value"},
                series=[{"name": "Spend", "type": "bar", "data": supp_values, "itemStyle": {"color": "#3b82f6"}}],
                echarts_options={
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": "3%", "right": "4%", "bottom": "15%", "containLabel": True},
                    "xAxis": {"type": "category", "data": supp_names, "axisLabel": {"rotate": 30, "interval": 0}},
                    "yAxis": {"type": "value"},
                    "series": [{"name": "Spend", "type": "bar", "data": supp_values, "itemStyle": {"color": "#3b82f6"}}]
                }
            )
        else:
            cat_names = [r.get("category", "") for r in overview_res.spend_by_category[:10]]
            cat_values = [r.get("category_spend", 0.0) for r in overview_res.spend_by_category[:10]]
            desc_chart = ChartSpec(
                chart_type="bar",
                title="Spend by Category",
                description="Category-level spend breakdown",
                x_axis={"type": "category", "data": cat_names},
                y_axis={"type": "value"},
                series=[{"name": "Spend", "type": "bar", "data": cat_values, "itemStyle": {"color": "#6366f1"}}],
                echarts_options={
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": "3%", "right": "4%", "bottom": "12%", "containLabel": True},
                    "xAxis": {"type": "category", "data": cat_names, "axisLabel": {"rotate": 25}},
                    "yAxis": {"type": "value"},
                    "series": [{"name": "Spend", "type": "bar", "data": cat_values, "itemStyle": {"color": "#6366f1"}}]
                }
            )

        kpi_metrics = [
            KPIMetric(label="Total Spend", value=self._format_currency(overview_res.total_spend, base_currency)),
            KPIMetric(label="Active Suppliers", value=f"{overview_res.supplier_count:,}"),
            KPIMetric(label="Transactions", value=f"{overview_res.transaction_count:,}"),
            KPIMetric(label="Avg Transaction", value=self._format_currency(overview_res.avg_transaction_value, base_currency))
        ]

        if pareto_res and pareto_res.tier_summary and wants_pareto:
            t_a = pareto_res.tier_summary.get("tier_A", {})
            kpi_metrics.append(KPIMetric(label="Tier A Suppliers (80% Spend)", value=f"{t_a.get('count', 0)}"))

        descriptive_payload = DescriptivePayload(
            summary=desc_summary,
            kpi_metrics=kpi_metrics,
            chart=desc_chart
        )

        # Diagnostic Layer: ONLY populate if user requested diagnostic analysis
        diagnostic_payload: Optional[DiagnosticPayload] = None
        if wants_diagnostic:
            root_causes: List[str] = []
            headline = "Diagnostic analysis across procurement dimensions."
            reconciliation = None
            pvm_waterfall = None

            if pvm_res and (pvm_res.prior_period_spend > 0 or pvm_res.current_period_spend > 0):
                pvm_waterfall = ChartSpec(
                    chart_type="waterfall",
                    title="Price-Volume-Mix Spend Decomposition",
                    description="Mathematical decomposition of period spend variance into Price, Volume, and Mix effects",
                    echarts_options={
                        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                        "xAxis": {
                            "type": "category",
                            "data": ["Prior Spend", "Price Effect", "Volume Effect", "Mix Effect", "Current Spend"]
                        },
                        "yAxis": {"type": "value"},
                        "series": [
                            {
                                "name": "Base",
                                "type": "bar",
                                "stack": "total",
                                "itemStyle": {"borderColor": "transparent", "color": "transparent"},
                                "data": [
                                    0,
                                    pvm_res.prior_period_spend,
                                    pvm_res.prior_period_spend + pvm_res.price_effect,
                                    pvm_res.prior_period_spend + pvm_res.price_effect + pvm_res.volume_effect,
                                    0
                                ]
                            },
                            {
                                "name": "Variance",
                                "type": "bar",
                                "stack": "total",
                                "data": [
                                    pvm_res.prior_period_spend,
                                    {"value": pvm_res.price_effect, "itemStyle": {"color": "#ef4444" if pvm_res.price_effect > 0 else "#10b981"}},
                                    {"value": pvm_res.volume_effect, "itemStyle": {"color": "#f59e0b" if pvm_res.volume_effect > 0 else "#3b82f6"}},
                                    {"value": pvm_res.mix_effect, "itemStyle": {"color": "#8b5cf6" if pvm_res.mix_effect > 0 else "#06b6d4"}},
                                    pvm_res.current_period_spend
                                ]
                            }
                        ]
                    }
                )

                p_sign = "+" if pvm_res.price_effect > 0 else ""
                v_sign = "+" if pvm_res.volume_effect > 0 else ""
                m_sign = "+" if pvm_res.mix_effect > 0 else ""

                headline = f"Spend variance of {self._format_currency(pvm_res.total_variance, base_currency)} was driven by Price ({p_sign}{self._format_currency(pvm_res.price_effect, base_currency)}) and Volume ({v_sign}{self._format_currency(pvm_res.volume_effect, base_currency)})."
                root_causes.append(f"Price Variance: {p_sign}{self._format_currency(pvm_res.price_effect, base_currency)} impact from unit price changes.")
                root_causes.append(f"Volume Variance: {v_sign}{self._format_currency(pvm_res.volume_effect, base_currency)} impact from consumption quantity shifts.")
                root_causes.append(f"Mix Variance: {m_sign}{self._format_currency(pvm_res.mix_effect, base_currency)} impact from SKU product substitution.")

                if pvm_res.top_price_increase_items:
                    top_item = pvm_res.top_price_increase_items[0]
                    root_causes.append(
                        f"Top Inflation Driver: Item '{top_item.get('item_id')}' unit price shifted from {top_item.get('price_prior')} to {top_item.get('price_curr')} ({self._format_currency(top_item.get('price_effect', 0), base_currency)} total price impact)."
                    )

                reconciliation = {
                    "prior_spend": pvm_res.prior_period_spend,
                    "current_spend": pvm_res.current_period_spend,
                    "price_effect": pvm_res.price_effect,
                    "volume_effect": pvm_res.volume_effect,
                    "mix_effect": pvm_res.mix_effect,
                    "unexplained_residual": pvm_res.unexplained_residual,
                    "is_balanced": pvm_res.reconciliation_check_pass
                }

            if pareto_res and pareto_res.tier_summary:
                t_a = pareto_res.tier_summary.get("tier_A", {})
                cnt_a = t_a.get("count", 0)
                pct_a = t_a.get("spend_pct", 0)
                root_causes.append(f"Pareto Concentration: {cnt_a} Class A suppliers account for {pct_a:.1f}% of total spend.")
                if not pvm_res or headline.startswith("Diagnostic analysis"):
                    headline = f"Pareto analysis shows high concentration: {cnt_a} Class A suppliers drive {pct_a:.1f}% of total spend."

            if dispersion_res and dispersion_res.items_analyzed_count > 0:
                root_causes.append(f"Price Dispersion: {dispersion_res.items_analyzed_count} items have cross-vendor price variances, with {self._format_currency(dispersion_res.total_harmonization_opportunity, base_currency)} addressable arbitrage.")

            if leakage_res and leakage_res.off_contract_spend > 0:
                leak_pct = round(100.0 - leakage_res.contract_compliance_rate_pct, 1)
                root_causes.append(f"Contract Leakage: {leak_pct}% of spend is off-contract ({self._format_currency(leakage_res.off_contract_spend, base_currency)}).")

            if root_causes or pvm_waterfall:
                diagnostic_payload = DiagnosticPayload(
                    headline=headline,
                    root_cause_breakdown=root_causes,
                    reconciliation=reconciliation,
                    waterfall_chart=pvm_waterfall
                )

        # Prescriptive Layer: ONLY populate if user requested actions/recommendations/playbook
        prescriptive_payload: Optional[PrescriptivePayload] = None
        if wants_prescriptive and playbook_res:
            prescriptive_payload = PrescriptivePayload(
                total_addressable_spend=playbook_res.total_addressable_spend,
                total_expected_savings=playbook_res.total_expected_savings,
                actions=[a.model_dump() for a in playbook_res.actions],
                risk_compliance_findings=[f.model_dump() for f in playbook_res.risk_compliance_findings]
            )

        # Compose narrative reflecting only active layers (deterministic fallback baseline)
        narrative_parts = [f"• Descriptive: {desc_summary}"]
        if diagnostic_payload and diagnostic_payload.headline:
            narrative_parts.append(f"• Diagnostic: {diagnostic_payload.headline}")
        if prescriptive_payload and playbook_res:
            narrative_parts.append(
                f"• Prescriptive: {len(playbook_res.actions)} actionable savings levers identified with total expected savings of {self._format_currency(playbook_res.total_expected_savings, base_currency)}."
            )
        insights_narrative = "\n".join(narrative_parts)

        # Stage 4: LLM Executive Synthesis (when configured)
        llm = self._get_chat_model()
        if llm:
            try:
                evidence_summary_lines = [
                    f"- Currency: {base_currency}",
                    f"- Total Spend: {self._format_currency(overview_res.total_spend, base_currency)}",
                    f"- Total Transactions: {overview_res.transaction_count:,}",
                    f"- Active Suppliers: {overview_res.supplier_count:,}",
                    f"- Average Transaction Value: {self._format_currency(overview_res.avg_transaction_value, base_currency)}",
                ]
                if overview_res.spend_by_category:
                    top_cats = ", ".join([f"{c.get('category')}: {self._format_currency(c.get('category_spend', 0), base_currency)}" for c in overview_res.spend_by_category[:5]])
                    evidence_summary_lines.append(f"- Top Categories: {top_cats}")
                if overview_res.top_suppliers:
                    top_supps = ", ".join([f"{s.get('supplier')}: {self._format_currency(s.get('supplier_spend', 0), base_currency)}" for s in overview_res.top_suppliers[:5]])
                    evidence_summary_lines.append(f"- Top Suppliers: {top_supps}")
                if diagnostic_payload:
                    evidence_summary_lines.append(f"- Diagnostic Headline: {diagnostic_payload.headline}")
                    for rc in diagnostic_payload.root_cause_breakdown:
                        evidence_summary_lines.append(f"- Diagnostic Root Cause: {rc}")
                if prescriptive_payload and playbook_res:
                    evidence_summary_lines.append(f"- Addressable Spend: {self._format_currency(playbook_res.total_addressable_spend, base_currency)}")
                    evidence_summary_lines.append(f"- Total Expected Savings: {self._format_currency(playbook_res.total_expected_savings, base_currency)}")
                    for act in playbook_res.actions[:3]:
                        evidence_summary_lines.append(f"- Action Lever [{act.lever_id}] {act.title}: Expected Savings {self._format_currency(act.expected_savings, base_currency)}, Effort: {act.effort_tier}")

                llm_prompt = (
                    f"User Prompt: \"{user_prompt}\"\n\n"
                    "Verified Procurement Evidence:\n" + "\n".join(evidence_summary_lines) + "\n\n"
                    "Instructions:\n"
                    "1. Provide a direct, professional 2-3 sentence executive answer addressing the user's prompt based solely on the verified numbers above.\n"
                    "2. DO NOT invent, estimate, or hallucinate any numbers or metrics outside the provided facts.\n"
                )

                logger.info("=" * 80)
                logger.info(f"[LLM REQUEST START] Provider: Google Gemini | Model: {settings.LLM_MODEL}")
                logger.info(f"User Prompt: \"{user_prompt}\"")
                logger.info("--- LLM PROMPT PAYLOAD ---")
                logger.info(llm_prompt)
                logger.info("-" * 80)

                llm_start_time = time.perf_counter()
                from langchain_core.messages import SystemMessage, HumanMessage
                llm_response = llm.invoke([
                    SystemMessage(content=DATA_AGENT_SYSTEM_PROMPT),
                    HumanMessage(content=llm_prompt)
                ])
                llm_duration_ms = round((time.perf_counter() - llm_start_time) * 1000, 2)

                raw_content = llm_response.content
                if isinstance(raw_content, list):
                    llm_text = "".join([
                        item.get("text", "") if isinstance(item, dict) else (getattr(item, "text", "") or str(item))
                        for item in raw_content
                    ]).strip()
                else:
                    llm_text = str(raw_content).strip()

                logger.info("--- LLM RESPONSE PAYLOAD ---")
                logger.info(llm_text)
                logger.info("-" * 80)
                logger.info(f"[LLM REQUEST COMPLETE] Duration: {llm_duration_ms}ms | Model: {settings.LLM_MODEL}")
                logger.info("=" * 80)

                if llm_text:
                    insights_narrative = llm_text
                    desc_summary = llm_text
                    descriptive_payload.summary = llm_text
            except Exception as e:
                logger.warning(f"[LLM REQUEST FAILED] Model: {settings.LLM_MODEL} - Error: {e}. Falling back to deterministic narrative.")

        # Tailored Follow-Ups based on intent
        if wants_prescriptive:
            follow_ups = [
                "Which specific suppliers caused the highest price variance?",
                "What is our tail spend consolidation opportunity by category?",
                "Are there any duplicate invoices detected in our data?",
                "How can we optimize payment terms to Net 60 days to free up cash?"
            ]
        elif wants_diagnostic:
            follow_ups = [
                "What cost-reduction levers and savings opportunities are available? (Prescriptive Insights)",
                "Which specific suppliers caused the highest price variance?",
                "What is our tail spend consolidation opportunity by category?",
                "How can we optimize payment terms to Net 60 days to free up cash?"
            ]
        else:
            follow_ups = [
                "Why did spend change compared to prior periods? (Diagnostic Root Cause)",
                "Which suppliers account for our top spend concentration?",
                "What cost-reduction levers and savings opportunities are available? (Prescriptive Insights)",
                "Show spend breakdown by supplier and category."
            ]

        total_duration = round((time.perf_counter() - start_time) * 1000, 2)

        final_response = QueryResponse(
            query_id=query_id,
            dataset_id=dataset_id,
            conversation_id=conversation_id,
            user_prompt=user_prompt,
            generated_sql=evidence_queries[0].sql_executed if evidence_queries else None,
            execution_time_ms=total_duration,
            status="success",
            currency=base_currency,
            descriptive=descriptive_payload,
            diagnostic=diagnostic_payload,
            prescriptive=prescriptive_payload,
            evidence_queries=evidence_queries,
            suggested_follow_ups=follow_ups,
            insights_summary=insights_narrative,
            chart_spec=desc_chart,
            kpi_metrics=kpi_metrics
        )

        events.append({
            "event": "final_result",
            "data": final_response.model_dump()
        })

        return final_response, events

    async def analyze_query_stream(
        self,
        dataset_id: str,
        parquet_path: str,
        user_prompt: str,
        columns_metadata: List[Dict[str, Any]],
        canonical_mapping: Dict[str, Any],
        base_currency: str = "INR",
        active_filters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Streams the execution events frame by frame via async generator."""
        _, events = self.execute_analysis_pipeline(
            dataset_id=dataset_id,
            parquet_path=parquet_path,
            user_prompt=user_prompt,
            columns_metadata=columns_metadata,
            canonical_mapping=canonical_mapping,
            base_currency=base_currency,
            active_filters=active_filters,
            conversation_id=conversation_id
        )
        for ev in events:
            yield ev

    async def analyze_query(
        self,
        dataset_id: str,
        parquet_path: str,
        user_prompt: str,
        columns_metadata: List[Dict[str, Any]],
        canonical_mapping: Optional[Dict[str, Any]] = None,
        base_currency: str = "INR",
        active_filters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None
    ) -> QueryResponse:
        """Non-streaming execution helper."""
        mapping = canonical_mapping or {}
        resp, _ = self.execute_analysis_pipeline(
            dataset_id=dataset_id,
            parquet_path=parquet_path,
            user_prompt=user_prompt,
            columns_metadata=columns_metadata,
            canonical_mapping=mapping,
            base_currency=base_currency,
            active_filters=active_filters,
            conversation_id=conversation_id
        )
        return resp


deep_data_agent = DeepDataAnalysisService()
