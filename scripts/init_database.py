"""Initialize database tables using SQLAlchemy metadata."""
import asyncio
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy.ext.asyncio import create_async_engine

from backend.app.core.models import Base
# Import all models to register them with Base.metadata
from backend.app.apps.auth.models import User, RefreshToken
from backend.app.apps.chat.models import (
    Message, MessageSignature, OfflineMessage, UserPublicKey
)
from backend.app.apps.guilds.models import Guild, GuildMembership, Channel


async def init_database():
    """Create all database tables."""
    print("=" * 60)
    print("Database Initialization for Chat Application")
    print("=" * 60)
    print()
    
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    print(f"🔗 Connecting to: {database_url.replace('chatpassword', '***')}")
    
    # Create engine
    engine = create_async_engine(database_url, echo=True)
    
    try:
        print("\n🔧 Creating all tables...")
        async with engine.begin() as conn:
            # Drop all tables (use with caution in production!)
            # await conn.run_sync(Base.metadata.drop_all)
            
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
        
        print("\n✅ All tables created successfully!")
        print("\nCreated tables:")
        for table in Base.metadata.sorted_tables:
            print(f"  ✓ {table.name}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        await engine.dispose()
    
    print("\n" + "=" * 60)
    print("Database initialization complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(init_database())
