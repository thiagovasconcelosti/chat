"""Data access helpers for guilds domain."""
from typing import Iterable, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Channel, Guild, GuildMembership


async def create_guild(session: AsyncSession, guild: Guild) -> Guild:
    session.add(guild)
    await session.flush()
    await session.refresh(guild)
    return guild


async def add_membership(session: AsyncSession, membership: GuildMembership) -> GuildMembership:
    session.add(membership)
    await session.flush()
    await session.refresh(membership)
    return membership


async def create_channel(session: AsyncSession, channel: Channel) -> Channel:
    session.add(channel)
    await session.flush()
    await session.refresh(channel)
    return channel


async def get_guild_by_id(session: AsyncSession, guild_id: int) -> Optional[Guild]:
    stmt = select(Guild).where(Guild.id == guild_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def get_user_guilds(session: AsyncSession, user_id: int) -> Iterable[Guild]:
    from sqlalchemy.orm import selectinload
    
    stmt = (
        select(Guild)
        .join(GuildMembership)
        .where(GuildMembership.user_id == user_id)
        .options(selectinload(Guild.channels))
        .order_by(Guild.created_at.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().unique().all()


async def get_channel_by_id(session: AsyncSession, channel_id: int) -> Optional[Channel]:
    stmt = select(Channel).where(Channel.id == channel_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def get_membership(session: AsyncSession, guild_id: int, user_id: int) -> Optional[GuildMembership]:
    stmt = select(GuildMembership).where(
        GuildMembership.guild_id == guild_id,
        GuildMembership.user_id == user_id,
    )
    result = await session.execute(stmt)
    return result.scalars().first()


async def list_guild_members(session: AsyncSession, guild_id: int) -> Iterable[GuildMembership]:
    """List all members of a guild."""
    stmt = select(GuildMembership).where(GuildMembership.guild_id == guild_id)
    result = await session.execute(stmt)
    return result.scalars().all()
