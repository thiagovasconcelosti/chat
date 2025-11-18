"""Script para atualizar nomes dos canais."""
import asyncio
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker


async def update_channel_names():
    """Atualiza os nomes dos canais geral e random."""
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=" * 60)
    print("Atualizando Nomes dos Canais")
    print("=" * 60)
    print()
    
    async with async_session_factory() as session:
        # Atualizar canal "geral" para "Geral"
        result = await session.execute(
            text("UPDATE channel SET name = 'Geral' WHERE name = 'geral'")
        )
        geral_count = result.rowcount
        
        # Atualizar canal "random" para "Off-Topic"
        result = await session.execute(
            text("UPDATE channel SET name = 'Off-Topic' WHERE name = 'random'")
        )
        random_count = result.rowcount
        
        await session.commit()
        
        print(f"✅ Canais atualizados com sucesso!")
        print(f"   'geral' → 'Geral': {geral_count} canal(is)")
        print(f"   'random' → 'Off-Topic': {random_count} canal(is)")
    
    print()
    print("=" * 60)
    print("Atualização completa!")
    print("=" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(update_channel_names())
