from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class ColumnMetadata(BaseModel):
    name: str
    data_type: str
    null_count: int = 0
    unique_count: int = 0
    sample_values: List[Any] = Field(default_factory=list)


class DatasetSummaryResponse(BaseModel):
    id: str
    name: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    row_count: int
    column_count: int
    base_currency: str = "INR"
    created_at: Optional[datetime] = None


class DatasetDetailResponse(DatasetSummaryResponse):
    parquet_path: str
    columns_metadata: List[ColumnMetadata] = Field(default_factory=list)
    summary_statistics: Dict[str, Any] = Field(default_factory=dict)
    canonical_mapping: Dict[str, Any] = Field(default_factory=dict)
    capabilities: Dict[str, Any] = Field(default_factory=dict)
    updated_at: Optional[datetime] = None


class DatasetMappingUpdateRequest(BaseModel):
    canonical_mapping: Dict[str, Optional[str]]
    base_currency: Optional[str] = "INR"


class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    total_rows: int
    limit: int
    offset: int
    columns: List[str]
    rows: List[Dict[str, Any]]
