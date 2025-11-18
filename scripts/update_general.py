"""Script para atualizar canal general para Geral."""
import asyncio
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker


async def update_general():
    """Atualiza o canal general para Geral."""
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=" * 60)
    print("Atualizando Canal 'general' para 'Geral'")
    print("=" * 60)
    print()
    
    async with async_session_factory() as session:
        # Atualizar canal "general" para "Geral"
        result = await session.execute(
            text("UPDATE channel SET name = 'Geral' WHERE name = 'general'")
        )
        count = result.rowcount
        
        await session.commit()
        
        print(f"✅ Canal atualizado com sucesso!")
        print(f"   'general' → 'Geral': {count} canal(is)")
    
    print()
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(update_general())
