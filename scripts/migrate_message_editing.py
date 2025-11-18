"""
Migration script to add message editing support.

This script adds:
1. edit_count column to message table
2. message_edit_history table

Run this after updating the models.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import text
from app.core.database import async_session_factory


async def run_migration():
    """Execute migration to add message editing support."""
    async with async_session_factory() as session:
        try:
            print("Starting migration for message editing support...")
            
            # Add edit_count column to message table if it doesn't exist
            print("Adding edit_count column to message table...")
            await session.execute(text("""
                ALTER TABLE message 
                ADD COLUMN IF NOT EXISTS edit_count INTEGER DEFAULT 0 NOT NULL;
            """))
            
            # Create message_edit_history table if it doesn't exist
            print("Creating message_edit_history table...")
            await session.execute(text("""
                CREATE TABLE IF NOT EXISTS message_edit_history (
                    id SERIAL PRIMARY KEY,
                    message_id INTEGER NOT NULL REFERENCES message(id) ON DELETE CASCADE,
                    old_content VARCHAR(4000) NOT NULL,
                    edited_by INTEGER NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
                    edited_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                    CONSTRAINT fk_message FOREIGN KEY (message_id) REFERENCES message(id) ON DELETE CASCADE,
                    CONSTRAINT fk_editor FOREIGN KEY (edited_by) REFERENCES "user"(id) ON DELETE CASCADE
                );
            """))
            
            # Create index on message_id for faster lookups
            print("Creating index on message_edit_history.message_id...")
            await session.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_message_edit_history_message_id 
                ON message_edit_history(message_id);
            """))
            
            # Create index on edited_by for audit queries
            print("Creating index on message_edit_history.edited_by...")
            await session.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_message_edit_history_edited_by 
                ON message_edit_history(edited_by);
            """))
            
            await session.commit()
            print("✅ Migration completed successfully!")
            
        except Exception as e:
            print(f"❌ Migration failed: {e}")
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(run_migration())
