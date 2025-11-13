"""Domain services for guild management."""
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.models import User
from . import repository
from .models import Channel, ChannelType, Guild, GuildMembership
from .schemas import ChannelCreate, GuildCreate


async def ensure_membership(session: AsyncSession, guild: Guild, user: User) -> GuildMembership:
    existing = await repository.get_membership(session, guild.id, user.id)
    if existing:
        return existing
    membership = GuildMembership(
        guild_id=guild.id,
        user_id=user.id,
        role="owner" if guild.owner_id == user.id else "member",
    )
    return await repository.add_membership(session, membership)


async def create_guild(session: AsyncSession, payload: GuildCreate, owner: User) -> Guild:
    guild = Guild(name=payload.name, owner_id=owner.id)
    guild = await repository.create_guild(session, guild)
    await ensure_membership(session, guild, owner)
    return guild


async def create_channel(session: AsyncSession, payload: ChannelCreate, user: User) -> Channel:
    guild = await repository.get_guild_by_id(session, payload.guild_id)
    if not guild:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guild not found")
    membership = await repository.get_membership(session, guild.id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of guild")
    channel = Channel(guild_id=guild.id, name=payload.name, type=payload.type)
    return await repository.create_channel(session, channel)


async def list_user_guilds(session: AsyncSession, user: User) -> list[Guild]:
    guilds = await repository.get_user_guilds(session, user.id)
    return list(guilds)


async def get_channel(session: AsyncSession, channel_id: int) -> Channel:
    channel = await repository.get_channel_by_id(session, channel_id)
    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Channel not found")
    return channel
