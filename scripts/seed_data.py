"""Seed script to create initial guild and channels."""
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


async def seed() -> None:
    # Get database URL from environment
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/chat_db"
    )
    
    engine = create_async_engine(database_url)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.email == "bartdjow@gmail.com"))
        user = result.scalars().first()
        if not user:
            password_hash = bcrypt.hashpw(b"923885", bcrypt.gensalt()).decode("utf-8")
            user = User(
                email="bartdjow@gmail.com",
                username="bartdjow",
                password_hash=password_hash,
                is_staff=True,
            )
            session.add(user)
            await session.flush()

        guild_result = await session.execute(select(Guild).where(Guild.name == "Corporate"))
        guild = guild_result.scalars().first()
        if not guild:
            guild = Guild(name="Corporate", owner_id=user.id)
            session.add(guild)
            await session.flush()
            session.add(GuildMembership(guild_id=guild.id, user_id=user.id, role="owner"))
            session.add(Channel(guild_id=guild.id, name="general", type=ChannelType.TEXT))
            session.add(Channel(guild_id=guild.id, name="meeting-room", type=ChannelType.VOICE))

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed())
