import logging
from sqlalchemy import text
from app.db.session import engine

logger = logging.getLogger("uvicorn.error")

MIGRATION_STATEMENTS = [
    "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"",
    
    # Datasets columns
    "ALTER TABLE datasets ADD COLUMN IF NOT EXISTS canonical_mapping JSONB DEFAULT '{}'::jsonb",
    "ALTER TABLE datasets ADD COLUMN IF NOT EXISTS capabilities JSONB DEFAULT '{}'::jsonb",
    "ALTER TABLE datasets ADD COLUMN IF NOT EXISTS base_currency VARCHAR(10) DEFAULT 'INR'",
    
    # Multi-turn Conversations
    """
    CREATE TABLE IF NOT EXISTS conversations (
        id VARCHAR(36) PRIMARY KEY,
        dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
        title VARCHAR(255) NOT NULL,
        active_filters JSONB DEFAULT '{}'::jsonb,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_conversations_dataset_id ON conversations(dataset_id)",
    
    # Conversation Messages
    """
    CREATE TABLE IF NOT EXISTS conversation_messages (
        id VARCHAR(36) PRIMARY KEY,
        conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
        query_id VARCHAR(36),
        role VARCHAR(20) NOT NULL,
        content TEXT NOT NULL,
        evidence_payload JSONB DEFAULT '{}'::jsonb,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_messages_conversation ON conversation_messages(conversation_id)",
    
    # Query History columns
    "ALTER TABLE query_history ADD COLUMN IF NOT EXISTS conversation_id VARCHAR(36) REFERENCES conversations(id) ON DELETE SET NULL",
    "ALTER TABLE query_history ADD COLUMN IF NOT EXISTS descriptive_payload JSONB DEFAULT '{}'::jsonb",
    "ALTER TABLE query_history ADD COLUMN IF NOT EXISTS diagnostic_payload JSONB DEFAULT '{}'::jsonb",
    "ALTER TABLE query_history ADD COLUMN IF NOT EXISTS prescriptive_payload JSONB DEFAULT '{}'::jsonb",
    "ALTER TABLE query_history ADD COLUMN IF NOT EXISTS evidence_queries JSONB DEFAULT '[]'::jsonb",
    "CREATE INDEX IF NOT EXISTS idx_query_history_conversation_id ON query_history(conversation_id)",
    
    # Playbook Config
    """
    CREATE TABLE IF NOT EXISTS playbook_config (
        id VARCHAR(36) PRIMARY KEY,
        dataset_id VARCHAR(36) REFERENCES datasets(id) ON DELETE CASCADE,
        lever_id VARCHAR(50) NOT NULL,
        is_enabled BOOLEAN DEFAULT TRUE,
        parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
        realization_factors JSONB NOT NULL DEFAULT '{"conservative": 0.4, "realistic": 0.65, "aggressive": 0.85}'::jsonb,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    # Procurement Actions
    """
    CREATE TABLE IF NOT EXISTS procurement_actions (
        id VARCHAR(36) PRIMARY KEY,
        dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
        query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL,
        lever_id VARCHAR(50) NOT NULL,
        title VARCHAR(255) NOT NULL,
        category VARCHAR(100),
        supplier_id VARCHAR(100),
        status VARCHAR(30) DEFAULT 'IDENTIFIED',
        addressable_spend NUMERIC(18, 2) NOT NULL DEFAULT 0.0,
        expected_savings NUMERIC(18, 2) NOT NULL DEFAULT 0.0,
        confidence_score NUMERIC(5, 2) NOT NULL DEFAULT 0.8,
        effort_tier VARCHAR(20) DEFAULT 'MEDIUM',
        action_details JSONB NOT NULL DEFAULT '{}'::jsonb,
        dismissal_reason TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "ALTER TABLE procurement_actions ADD COLUMN IF NOT EXISTS query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL",
    "ALTER TABLE procurement_actions ADD COLUMN IF NOT EXISTS dismissal_reason TEXT",
    "CREATE INDEX IF NOT EXISTS idx_actions_dataset_id ON procurement_actions(dataset_id)",
    "CREATE INDEX IF NOT EXISTS idx_actions_status ON procurement_actions(status)"
]


async def run_migrations():
    """Applies additive schema migrations to ensure all canonical procurement columns exist."""
    success_count = 0
    for stmt in MIGRATION_STATEMENTS:
        s = stmt.strip()
        if not s:
            continue
        try:
            async with engine.begin() as conn:
                await conn.execute(text(s))
            success_count += 1
        except Exception as e:
            logger.warning(f"Migration statement note ({s[:40]}...): {e}")
    logger.info(f"Database schema auto-migration finished ({success_count}/{len(MIGRATION_STATEMENTS)} statements verified).")
