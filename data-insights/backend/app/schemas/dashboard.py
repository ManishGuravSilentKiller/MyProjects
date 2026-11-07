from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from datetime import datetime


class WidgetPosition(BaseModel):
    x: int = 0
    y: int = 0
    w: int = 6
    h: int = 4


class CreateWidgetRequest(BaseModel):
    dataset_id: str
    query_id: Optional[str] = None
    title: str
    widget_type: str = "chart"  # chart, kpi, table
    chart_spec: Optional[Dict[str, Any]] = None
    kpi_data: Optional[Dict[str, Any]] = None
    grid_position: WidgetPosition = Field(default_factory=WidgetPosition)


class DashboardWidgetResponse(BaseModel):
    id: str
    dataset_id: str
    query_id: Optional[str] = None
    title: str
    widget_type: str
    chart_spec: Optional[Dict[str, Any]] = None
    kpi_data: Optional[Dict[str, Any]] = None
    grid_position: Dict[str, Any]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
