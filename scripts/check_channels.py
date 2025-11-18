"""Script simples para verificar os nomes dos canais."""
import asyncio
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker


async def check_channels():
    """Verifica os nomes dos canais."""
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=" * 60)
    print("Canais no Banco de Dados")
    print("=" * 60)
    print()
    
    async with async_session_factory() as session:
        result = await session.execute(
            text("SELECT id, guild_id, name, type FROM channel ORDER BY id")
        )
        channels = result.fetchall()
        
        if channels:
            for channel in channels:
                print(f"ID: {channel[0]}, Guild: {channel[1]}, Nome: '{channel[2]}', Tipo: {channel[3]}")
        else:
            print("Nenhum canal encontrado.")
    
    print()
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(check_channels())
