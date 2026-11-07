from sqlalchemy import Column, String, BigInteger, Integer, Float, Text, DateTime, ForeignKey, Boolean, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.session import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_format = Column(String(20), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    parquet_path = Column(String(500), nullable=False)
    row_count = Column(BigInteger, default=0)
    column_count = Column(Integer, default=0)
    columns_metadata = Column(JSONB, default=list)
    summary_statistics = Column(JSONB, default=dict)
    canonical_mapping = Column(JSONB, default=dict)
    capabilities = Column(JSONB, default=dict)
    base_currency = Column(String(10), default="INR")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    active_filters = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    query_id = Column(String(36), nullable=True)
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    evidence_payload = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    user_prompt = Column(Text, nullable=False)
    generated_sql = Column(Text, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    status = Column(String(50), default="success")
    error_message = Column(Text, nullable=True)
    insights_summary = Column(Text, nullable=True)
    chart_spec = Column(JSONB, nullable=True)
    kpi_metrics = Column(JSONB, nullable=True)
    descriptive_payload = Column(JSONB, default=dict)
    diagnostic_payload = Column(JSONB, default=dict)
    prescriptive_payload = Column(JSONB, default=dict)
    evidence_queries = Column(JSONB, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DashboardWidget(Base):
    __tablename__ = "dashboard_widgets"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    query_id = Column(String(36), ForeignKey("query_history.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    widget_type = Column(String(50), nullable=False)  # 'chart', 'kpi', 'table'
    chart_spec = Column(JSONB, nullable=True)
    kpi_data = Column(JSONB, nullable=True)
    grid_position = Column(JSONB, default=lambda: {"x": 0, "y": 0, "w": 6, "h": 4})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PlaybookConfig(Base):
    __tablename__ = "playbook_config"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True)
    lever_id = Column(String(50), nullable=False)
    is_enabled = Column(Boolean, default=True)
    parameters = Column(JSONB, nullable=False, default=dict)
    realization_factors = Column(
        JSONB,
        nullable=False,
        default=lambda: {"conservative": 0.4, "realistic": 0.65, "aggressive": 0.85}
    )
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ProcurementAction(Base):
    __tablename__ = "procurement_actions"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    query_id = Column(String(36), ForeignKey("query_history.id", ondelete="SET NULL"), nullable=True)
    lever_id = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(100), nullable=True)
    supplier_id = Column(String(100), nullable=True)
    status = Column(String(30), default="IDENTIFIED")  # 'IDENTIFIED', 'ACCEPTED', 'DISMISSED', 'REALIZED'
    addressable_spend = Column(Numeric(18, 2), nullable=False, default=0.0)
    expected_savings = Column(Numeric(18, 2), nullable=False, default=0.0)
    confidence_score = Column(Numeric(5, 2), nullable=False, default=0.8)
    effort_tier = Column(String(20), default="MEDIUM")  # 'LOW', 'MEDIUM', 'HIGH'
    action_details = Column(JSONB, nullable=False, default=dict)
    dismissal_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
