"""Media signalling API endpoints."""
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ....dependencies.auth import get_current_user
from ....dependencies.database import get_db_session
from .. import services

router = APIRouter(prefix="/media", tags=["media"])


class SDPOffer(BaseModel):
    """SDP offer para negociação WebRTC."""
    type: str  # "offer"
    sdp: str   # SDP string


@router.post("/channels/{channel_id}/join/voice")
async def join_voice_channel(
    channel_id: int,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """Conecta usuário a canal de voz."""
    return await services.join_voice_channel(session, channel_id, user)


@router.post("/channels/{channel_id}/join/text")
async def join_text_channel(
    channel_id: int,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """
    Conecta usuário a canal de texto via Ion SFU (Data Channels).
    Retorna credenciais WebRTC para estabelecer conexão.
    """
    return await services.join_text_channel_session(session, channel_id, user)


@router.post("/channels/{channel_id}/publish")
async def publish(
    channel_id: int,
    sdp_offer: SDPOffer,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """Publica stream (áudio/vídeo/data) no canal."""
    return await services.publish_to_channel(
        session,
        channel_id,
        user,
        sdp_offer.model_dump()
    )


@router.post("/channels/{channel_id}/subscribe")
async def subscribe(
    channel_id: int,
    sdp_offer: SDPOffer,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """Inscreve-se para receber streams de outros participantes."""
    return await services.subscribe_to_channel(
        session,
        channel_id,
        user,
        sdp_offer.model_dump()
    )
