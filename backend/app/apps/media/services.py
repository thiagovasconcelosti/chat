"""Media signalling services."""
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.models import User
from ..guilds import repository as guild_repository
from ..guilds.models import ChannelType
from ..guilds.services import get_channel
from .sfu_client import ion_client


async def join_voice_channel(session: AsyncSession, channel_id: int, user: User) -> dict:
    """
    Conecta usuário a um canal de voz usando Ion SFU.
    Cria ou reutiliza sessão existente com ID determinística.
    """
    channel = await get_channel(session, channel_id)
    if channel.type != ChannelType.VOICE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a voice channel")

    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership required")

    # Garantir que a sessão existe no Ion SFU
    await ion_client.create_or_get_session(channel_id)
    
    # Conectar usuário à sessão
    response = await ion_client.join(channel_id, user.id)
    return response


async def join_text_channel_session(session: AsyncSession, channel_id: int, user: User) -> dict:
    """
    Conecta usuário a um canal de texto usando Ion SFU (Data Channels).
    Cria ou reutiliza sessão existente com ID determinística.
    """
    channel = await get_channel(session, channel_id)
    if channel.type != ChannelType.TEXT:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a text channel")

    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership required")

    # Garantir que a sessão existe no Ion SFU
    await ion_client.create_or_get_session(channel_id)
    
    # Conectar usuário à sessão
    response = await ion_client.join(channel_id, user.id)
    return response


async def publish_to_channel(
    session: AsyncSession,
    channel_id: int,
    user: User,
    sdp_offer: dict[str, Any]
) -> dict:
    """
    Publica stream (áudio/vídeo/data) no canal.
    """
    channel = await get_channel(session, channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership required")

    response = await ion_client.publish(channel_id, user.id, sdp_offer)
    return response


async def subscribe_to_channel(
    session: AsyncSession,
    channel_id: int,
    user: User,
    sdp_offer: dict[str, Any]
) -> dict:
    """
    Inscreve-se para receber streams de outros participantes.
    """
    channel = await get_channel(session, channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership required")

    response = await ion_client.subscribe(channel_id, user.id, sdp_offer)
    return response