"""Script to setup PostgreSQL indexes for full-text search.

This script creates the necessary indexes for message search functionality
using the pg_trgm extension for fuzzy text matching.

Usage:
    python scripts/setup_indexes.py
    
Environment variables:
    DATABASE_URL: PostgreSQL connection string (optional)
                 Default: postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db
"""
import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker


async def setup_indexes():
    """Create PostgreSQL indexes for search functionality."""
    # Get database URL from environment or use default
    database_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url, echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        print("🔧 Setting up PostgreSQL indexes...")
        
        # Enable pg_trgm extension (should already be enabled by init-db.sql)
        print("✓ Enabling pg_trgm extension...")
        await session.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm;"))
        
        # Create trigram index for message content (fuzzy search)
        print("✓ Creating trigram index on message.content...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_message_content_trgm 
            ON message USING gin(content gin_trgm_ops);
        """))
        
        # Create index for channel + created_at (common query pattern)
        print("✓ Creating composite index on message (channel_id, created_at)...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_message_channel_created 
            ON message(channel_id, created_at DESC);
        """))
        
        # Create index for author queries
        print("✓ Creating index on message.author_id...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_message_author 
            ON message(author_id);
        """))
        
        # Create partial index for undelivered offline messages
        print("✓ Creating partial index on offline_message...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_offline_message_user_pending
            ON offline_message(user_id) 
            WHERE delivered_at IS NULL;
        """))
        
        # Create index for message signatures
        print("✓ Creating index on message_signature...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_message_signature_message
            ON message_signature(message_id);
        """))
        
        # Create index for active user public keys
        print("✓ Creating partial index on user_public_key...")
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_public_key_active
            ON user_public_key(user_id) 
            WHERE is_active = true;
        """))
        
        await session.commit()
        print("\n✅ All indexes created successfully!")
        
        # Show created indexes
        print("\n📊 Indexes summary:")
        result = await session.execute(text("""
            SELECT 
                schemaname,
                tablename,
                indexname,
                indexdef
            FROM pg_indexes
            WHERE schemaname = 'public'
            AND indexname LIKE 'idx_%'
            ORDER BY tablename, indexname;
        """))
        
        for row in result:
            print(f"  • {row.tablename}.{row.indexname}")
    
    await engine.dispose()


if __name__ == "__main__":
    print("=" * 60)
    print("PostgreSQL Index Setup for Chat Application")
    print("=" * 60)
    print()
    
    try:
        asyncio.run(setup_indexes())
        print("\n✅ Setup completed successfully!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
    
    print("\n" + "=" * 60)
    print("You can now run the application!")
    print("=" * 60)
