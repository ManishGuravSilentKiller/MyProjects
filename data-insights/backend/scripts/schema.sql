-- =============================================================================
-- Data Insights Master PostgreSQL Schema
-- Governed by Article III of CONSTITUTION.md
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Datasets Catalog Table
CREATE TABLE IF NOT EXISTS datasets (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_format VARCHAR(20) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    parquet_path VARCHAR(500) NOT NULL,
    row_count BIGINT DEFAULT 0,
    column_count INT DEFAULT 0,
    columns_metadata JSONB DEFAULT '[]'::jsonb,
    summary_statistics JSONB DEFAULT '{}'::jsonb,
    canonical_mapping JSONB DEFAULT '{}'::jsonb,
    capabilities JSONB DEFAULT '{}'::jsonb,
    base_currency VARCHAR(10) DEFAULT 'INR',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_datasets_created_at ON datasets(created_at DESC);

-- Multi-turn Conversational Context
CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    active_filters JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_conversations_dataset_id ON conversations(dataset_id);

CREATE TABLE IF NOT EXISTS conversation_messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    query_id VARCHAR(36),
    role VARCHAR(20) NOT NULL, -- 'user', 'assistant', 'system'
    content TEXT NOT NULL,
    evidence_payload JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation ON conversation_messages(conversation_id);

-- Analytical Query History Table
CREATE TABLE IF NOT EXISTS query_history (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) REFERENCES datasets(id) ON DELETE CASCADE,
    conversation_id VARCHAR(36) REFERENCES conversations(id) ON DELETE SET NULL,
    user_prompt TEXT NOT NULL,
    generated_sql TEXT,
    execution_time_ms FLOAT,
    status VARCHAR(50) DEFAULT 'success',
    error_message TEXT,
    insights_summary TEXT,
    chart_spec JSONB,
    kpi_metrics JSONB,
    descriptive_payload JSONB DEFAULT '{}'::jsonb,
    diagnostic_payload JSONB DEFAULT '{}'::jsonb,
    prescriptive_payload JSONB DEFAULT '{}'::jsonb,
    evidence_queries JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_query_history_dataset_id ON query_history(dataset_id);
CREATE INDEX IF NOT EXISTS idx_query_history_conversation_id ON query_history(conversation_id);
CREATE INDEX IF NOT EXISTS idx_query_history_created_at ON query_history(created_at DESC);

-- Pinned Dashboard Widgets Table
CREATE TABLE IF NOT EXISTS dashboard_widgets (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) REFERENCES datasets(id) ON DELETE CASCADE,
    query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    widget_type VARCHAR(50) NOT NULL, -- 'chart', 'kpi', 'table'
    chart_spec JSONB,
    kpi_data JSONB,
    grid_position JSONB DEFAULT '{"x": 0, "y": 0, "w": 6, "h": 4}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_dashboard_widgets_dataset_id ON dashboard_widgets(dataset_id);

-- Playbook Configuration
CREATE TABLE IF NOT EXISTS playbook_config (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) REFERENCES datasets(id) ON DELETE CASCADE,
    lever_id VARCHAR(50) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    realization_factors JSONB NOT NULL DEFAULT '{"conservative": 0.4, "realistic": 0.65, "aggressive": 0.85}'::jsonb,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Prescriptive Actions and Funnel
CREATE TABLE IF NOT EXISTS procurement_actions (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL,
    lever_id VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    supplier_id VARCHAR(100),
    status VARCHAR(30) DEFAULT 'IDENTIFIED', -- 'IDENTIFIED', 'ACCEPTED', 'DISMISSED', 'REALIZED'
    addressable_spend NUMERIC(18, 2) NOT NULL DEFAULT 0.0,
    expected_savings NUMERIC(18, 2) NOT NULL DEFAULT 0.0,
    confidence_score NUMERIC(5, 2) NOT NULL DEFAULT 0.8,
    effort_tier VARCHAR(20) DEFAULT 'MEDIUM', -- 'LOW', 'MEDIUM', 'HIGH'
    action_details JSONB NOT NULL DEFAULT '{}'::jsonb,
    dismissal_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_actions_status ON procurement_actions(status);
CREATE INDEX IF NOT EXISTS idx_actions_dataset ON procurement_actions(dataset_id);
