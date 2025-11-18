"""Script para criar um usuário administrador."""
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


async def create_admin():
    """Cria um usuário administrador e guild inicial."""
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=" * 60)
    print("Criação de Usuário Administrador")
    print("=" * 60)
    print()
    
    async with async_session_factory() as session:
        # Criar usuário admin
        email = "bartdjow@gmail.com"
        username = "bartdjow"
        password = "923885"
        
        # Verificar se usuário já existe
        result = await session.execute(select(User).where(User.email == email))
        existing_user = result.scalars().first()
        
        if existing_user:
            print(f"⚠️  Usuário '{username}' já existe!")
            print(f"   Email: {email}")
            print(f"   ID: {existing_user.id}")
            user = existing_user
        else:
            # Hash da senha
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode("utf-8")
            
            # Criar usuário
            user = User(
                email=email,
                username=username,
                password_hash=password_hash,
                is_staff=True,
                is_active=True
            )
            session.add(user)
            await session.flush()
            
            print(f"✅ Usuário '{username}' criado com sucesso!")
            print(f"   Email: {email}")
            print(f"   Senha: {password}")
            print(f"   ID: {user.id}")
        
        print()
        
        # Criar guild "SuperChat" se não existir
        guild_result = await session.execute(select(Guild).where(Guild.name == "SuperChat"))
        guild = guild_result.scalars().first()
        
        if not guild:
            guild = Guild(name="SuperChat", owner_id=user.id)
            session.add(guild)
            await session.flush()
            
            # Adicionar membership
            session.add(GuildMembership(guild_id=guild.id, user_id=user.id, role="owner"))
            
            # Criar canais padrão
            session.add(Channel(guild_id=guild.id, name="Geral", type=ChannelType.TEXT))
            session.add(Channel(guild_id=guild.id, name="Off-Topic", type=ChannelType.TEXT))
            session.add(Channel(guild_id=guild.id, name="meeting-room", type=ChannelType.VOICE))
            session.add(Channel(guild_id=guild.id, name="conference", type=ChannelType.VOICE))
            
            print(f"✅ Guild 'SuperChat' criada com sucesso!")
            print(f"   ID: {guild.id}")
            print(f"   Owner: {user.username}")
            print(f"   Canais: Geral, Off-Topic, meeting-room, conference")
        else:
            # Verificar se usuário já é membro
            membership_result = await session.execute(
                select(GuildMembership).where(
                    GuildMembership.guild_id == guild.id,
                    GuildMembership.user_id == user.id
                )
            )
            membership = membership_result.scalars().first()
            
            if not membership:
                session.add(GuildMembership(guild_id=guild.id, user_id=user.id, role="admin"))
                print(f"✅ Usuário '{username}' adicionado à guild 'SuperChat'")
            else:
                print(f"⚠️  Guild 'SuperChat' já existe")
                print(f"   Usuário '{username}' já é membro")
        
        await session.commit()
    
    print()
    print("=" * 60)
    print("Configuração completa!")
    print("=" * 60)
    print()
    print("🔐 Credenciais de Login:")
    print(f"   Email: {email}")
    print(f"   Senha: {password}")
    print()
    print("🚀 Agora você pode fazer login na aplicação!")
    print()


if __name__ == "__main__":
    asyncio.run(create_admin())
