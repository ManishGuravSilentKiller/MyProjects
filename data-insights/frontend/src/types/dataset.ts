export interface ColumnMetadata {
  name: string;
  data_type: string;
  null_count: number;
  unique_count: number;
  sample_values: (string | number | boolean | null)[];
}

export interface ColumnRoleAssignment {
  canonical_role: string;
  column_name: string | null;
  confidence: number;
  sample_values?: (string | number | boolean | null)[];
}

export interface SpendCapabilities {
  has_spend: boolean;
  has_dates: boolean;
  has_supplier: boolean;
  has_category: boolean;
  has_item: boolean;
  has_pvm_capability: boolean;
  has_price_dispersion_capability: boolean;
  has_contract_leakage_capability: boolean;
  has_duplicate_capability: boolean;
  has_tail_spend_capability: boolean;
  has_payment_terms_capability: boolean;
}

export interface DatasetSummary {
  id: string;
  name: string;
  original_filename: string;
  file_format: string;
  file_size_bytes: number;
  row_count: number;
  column_count: number;
  base_currency?: string;
  created_at?: string;
}

export interface DatasetDetail extends DatasetSummary {
  parquet_path: string;
  columns_metadata: ColumnMetadata[];
  summary_statistics: Record<string, unknown>;
  canonical_mapping?: Record<string, ColumnRoleAssignment>;
  capabilities?: SpendCapabilities;
  updated_at?: string;
}

export interface DatasetPreview {
  dataset_id: string;
  total_rows: number;
  limit: number;
  offset: number;
  columns: string[];
  rows: Record<string, unknown>[];
}
