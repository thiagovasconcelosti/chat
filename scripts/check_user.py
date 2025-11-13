"""Verificar usuário no banco."""
import asyncio
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from backend.app.apps.auth.models import User
from backend.app.apps.chat.models import Message, MessageSignature, OfflineMessage, UserPublicKey
from backend.app.apps.guilds.models import Channel, ChannelType, Guild, GuildMembership

async def check_user():
    engine = create_async_engine("postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        result = await session.execute(select(User).where(User.email == "bartdjow@gmail.com"))
        user = result.scalars().first()
        
        if user:
            print(f"✅ Usuário encontrado:")
            print(f"   ID: {user.id}")
            print(f"   Email: {user.email}")
            print(f"   Username: {user.username}")
            print(f"   Is Active: {user.is_active}")
            print(f"   Is Staff: {user.is_staff}")
            print(f"   Password Hash (primeiros 60 chars): {user.password_hash[:60]}...")
            print()
            
            # Testar a verificação de senha
            import bcrypt
            test_password = "admin123"
            is_valid = bcrypt.checkpw(test_password.encode("utf-8"), user.password_hash.encode("utf-8"))
            print(f"🔐 Teste de senha '{test_password}': {'✅ VÁLIDA' if is_valid else '❌ INVÁLIDA'}")
        else:
            print("❌ Usuário não encontrado")
    
    await engine.dispose()

asyncio.run(check_user())
