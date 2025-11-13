"""Script para resetar a senha do usuário."""
import asyncio
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from backend.app.apps.auth.models import User
from backend.app.apps.chat.models import Message, MessageSignature, OfflineMessage, UserPublicKey
from backend.app.apps.guilds.models import Channel, ChannelType, Guild, GuildMembership


async def reset_password():
    """Reseta a senha do usuário."""
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=" * 60)
    print("Reset de Senha - Chat Corporativo")
    print("=" * 60)
    print()
    
    # Credenciais
    email = "bartdjow@gmail.com"
    new_password = "admin123"
    
    async with async_session_factory() as session:
        # Buscar usuário
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalars().first()
        
        if not user:
            print(f"❌ Usuário com email '{email}' não encontrado!")
            return
        
        # Gerar novo hash
        password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode("utf-8")
        
        # Atualizar senha
        user.password_hash = password_hash
        await session.commit()
        
        print(f"✅ Senha atualizada com sucesso!")
        print()
        print("🔐 Novas Credenciais:")
        print(f"   Email: {email}")
        print(f"   Senha: {new_password}")
        print(f"   Username: {user.username}")
        print()
        print("🚀 Tente fazer login novamente!")
        print()
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(reset_password())
