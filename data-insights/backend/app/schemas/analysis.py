from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class KPIMetric(BaseModel):
    label: str
    value: Any
    previous_value: Optional[Any] = None
    change_pct: Optional[float] = None
    format: Optional[str] = "standard"  # currency, percentage, number


class ChartSpec(BaseModel):
    chart_type: str = "bar"  # bar, line, pie, waterfall, area
    title: str
    description: Optional[str] = None
    x_axis: Optional[Dict[str, Any]] = None
    y_axis: Optional[Dict[str, Any]] = None
    series: List[Dict[str, Any]] = Field(default_factory=list)
    echarts_options: Dict[str, Any] = Field(default_factory=dict)


class EvidenceQuery(BaseModel):
    evidence_id: str
    tool_called: str
    sql_executed: str
    duration_ms: float = 0.0


class DescriptivePayload(BaseModel):
    summary: str = ""
    kpi_metrics: List[KPIMetric] = Field(default_factory=list)
    chart: Optional[ChartSpec] = None


class DiagnosticPayload(BaseModel):
    headline: str = ""
    root_cause_breakdown: List[str] = Field(default_factory=list)
    reconciliation: Optional[Dict[str, Any]] = None
    waterfall_chart: Optional[ChartSpec] = None


class PrescriptivePayload(BaseModel):
    total_addressable_spend: float = 0.0
    total_expected_savings: float = 0.0
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    risk_compliance_findings: List[Dict[str, Any]] = Field(default_factory=list)


class QueryRequest(BaseModel):
    dataset_id: str
    conversation_id: Optional[str] = None
    prompt: str = Field(..., min_length=2, max_length=2000)
    active_filters: Optional[Dict[str, Any]] = None


class QueryResponse(BaseModel):
    query_id: str
    dataset_id: str
    conversation_id: Optional[str] = None
    user_prompt: str
    generated_sql: Optional[str] = None
    execution_time_ms: float
    status: str = "success"
    error_message: Optional[str] = None
    currency: str = "INR"

    # 3-Layer Procurement Analytics Structure
    descriptive: DescriptivePayload = Field(default_factory=DescriptivePayload)
    diagnostic: Optional[DiagnosticPayload] = None
    prescriptive: Optional[PrescriptivePayload] = None

    # Audit & Grounding
    evidence_queries: List[EvidenceQuery] = Field(default_factory=list)
    suggested_follow_ups: List[str] = Field(default_factory=list)

    # Backward-compatible fields
    insights_summary: Optional[str] = ""
    chart_spec: Optional[ChartSpec] = None
    kpi_metrics: List[KPIMetric] = Field(default_factory=list)
    created_at: Optional[datetime] = None


class ActionStatusUpdateRequest(BaseModel):
    status: str  # "ACCEPTED", "DISMISSED", "REALIZED"
    dismissal_reason: Optional[str] = None
