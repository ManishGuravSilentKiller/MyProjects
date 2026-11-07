export interface KPIMetric {
  label: string;
  value: string | number;
  previous_value?: string | number;
  change_pct?: number;
  format?: 'standard' | 'currency' | 'percentage';
}

export interface ChartSpec {
  chart_type: 'bar' | 'line' | 'pie' | 'scatter' | 'area' | 'heatmap' | 'waterfall';
  title: string;
  description?: string;
  x_axis?: {
    type?: string;
    data?: (string | number)[];
  };
  y_axis?: {
    type?: string;
  };
  series?: {
    name?: string;
    type?: string;
    stack?: string;
    data: (string | number | Record<string, unknown>)[];
    itemStyle?: Record<string, unknown>;
  }[];
  echarts_options?: Record<string, unknown>;
}

export interface EvidenceQuery {
  evidence_id: string;
  tool_called: string;
  sql_executed: string;
  duration_ms: number;
}

export interface DescriptivePayload {
  summary: string;
  kpi_metrics: KPIMetric[];
  chart?: ChartSpec;
}

export interface DiagnosticPayload {
  headline: string;
  root_cause_breakdown: string[];
  reconciliation: {
    prior_spend: number;
    current_spend: number;
    price_effect: number;
    volume_effect: number;
    mix_effect: number;
    unexplained_residual: number;
    is_balanced: boolean;
  };
  waterfall_chart?: ChartSpec;
}

export interface SavingsRange {
  conservative: number;
  realistic: number;
  aggressive: number;
}

export interface PrescriptiveAction {
  action_id: string;
  lever_id: string;
  title: string;
  category?: string;
  supplier_id?: string;
  impact_rank: number;
  addressable_spend: number;
  expected_savings: number;
  savings_range: SavingsRange;
  confidence_score: number;
  effort_tier: 'LOW' | 'MEDIUM' | 'HIGH';
  suggested_owner: string;
  causality_caveat?: string;
  kpi_to_monitor?: string;
  action_details?: Record<string, unknown>;
}

export interface RiskComplianceFinding {
  finding_id: string;
  type: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH';
  description: string;
  recovery_potential: number;
  line_identifiers?: string[];
}

export interface PrescriptivePayload {
  total_addressable_spend: number;
  total_expected_savings: number;
  actions: PrescriptiveAction[];
  risk_compliance_findings: RiskComplianceFinding[];
}

export interface PipelineStreamEvent {
  stage: 'RESOLVING_CONTEXT' | 'PLANNING' | 'EXECUTING_TOOLS' | 'VALIDATING' | 'COMPOSING' | 'COMPLETED';
  message: string;
  tool?: string;
  duration_ms?: number;
  is_balanced?: boolean;
}

export interface QueryRequest {
  dataset_id: string;
  prompt: string;
  conversation_id?: string;
  active_filters?: Record<string, unknown>;
}

export interface QueryResponse {
  query_id: string;
  dataset_id: string;
  conversation_id?: string;
  user_prompt: string;
  generated_sql?: string;
  execution_time_ms: number;
  status: 'success' | 'error';
  error_message?: string;
  currency?: string;

  // 3-Layer Procurement Analytics Structure
  descriptive?: DescriptivePayload;
  diagnostic?: DiagnosticPayload;
  prescriptive?: PrescriptivePayload;

  // Evidence & Grounding
  evidence_queries?: EvidenceQuery[];
  suggested_follow_ups?: string[];

  // Backward compatibility
  insights_summary?: string;
  chart_spec?: ChartSpec;
  kpi_metrics?: KPIMetric[];
  created_at?: string;
}
