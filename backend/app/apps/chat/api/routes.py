"""Chat HTTP endpoints."""
from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ....dependencies.auth import get_current_user
from ....dependencies.database import get_db_session
from .. import services
from ..offline import offline_message_service
from ..schemas import MessageCreate, MessageCreateInternal, MessageRead, MessageUpdate
from ..search import message_search_service

router = APIRouter(prefix="/channels", tags=["chat"])


@router.post("/{channel_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def post_message(
    channel_id: int,
    payload: MessageCreate,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> MessageRead:
    internal_payload = MessageCreateInternal(
        channel_id=channel_id, 
        content=payload.content,
        reply_to_id=payload.reply_to_id
    )
    message = await services.send_message(session, user, internal_payload)
    await session.commit()
    # O repository já carrega os relacionamentos necessários
    return MessageRead.model_validate(message)


@router.get("/{channel_id}/messages", response_model=list[MessageRead])
async def get_messages(
    channel_id: int,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> list[MessageRead]:
    messages = await services.fetch_recent_messages(session, user, channel_id)
    return [MessageRead.model_validate(message) for message in messages]


# Message management endpoints (note: these are on /messages, not /channels/{id}/messages)
message_router = APIRouter(prefix="/messages", tags=["chat"])


@message_router.patch("/{message_id}", response_model=MessageRead)
async def edit_message(
    message_id: int,
    payload: MessageUpdate,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> MessageRead:
    message = await services.edit_message(session, user, message_id, payload)
    await session.commit()
    # O repository já carrega os relacionamentos necessários
    
    # Broadcast edição para outros usuários conectados no canal
    from .websocket import broadcast_message_edited
    message_data = MessageRead.model_validate(message).model_dump(mode="json")
    await broadcast_message_edited(message.channel_id, message_data)
    
    return MessageRead.model_validate(message)


@message_router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    message_id: int,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> None:
    await services.delete_message(session, user, message_id)
    await session.commit()


@message_router.get("/offline", response_model=list[MessageRead])
async def get_offline_messages(
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> list[MessageRead]:
    """
    Busca todas as mensagens offline pendentes para o usuário atual.
    Cliente deve chamar isso logo após reconexão.
    """
    messages = await offline_message_service.get_pending_messages(session, user.id)
    
    # Marcar como entregues
    if messages:
        message_ids = [m.id for m in messages]
        await offline_message_service.mark_as_delivered(session, user.id, message_ids)
        await session.commit()
    
    return [MessageRead.model_validate(m) for m in messages]


@message_router.get("/offline/count", response_model=dict[str, int])
async def get_offline_messages_count(
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict[str, int]:
    """Retorna a contagem de mensagens offline pendentes."""
    count = await offline_message_service.get_pending_count(session, user.id)
    return {"count": count}


@message_router.get("/search", response_model=dict)
async def search_messages(
    q: str = Query(..., min_length=1, max_length=200, description="Texto a buscar"),
    channel_id: int | None = Query(None, description="ID do canal para filtrar"),
    author_id: int | None = Query(None, description="ID do autor para filtrar"),
    after: datetime | None = Query(None, description="Mensagens após esta data (ISO 8601)"),
    before: datetime | None = Query(None, description="Mensagens antes desta data (ISO 8601)"),
    limit: int = Query(50, ge=1, le=100, description="Número de resultados por página"),
    offset: int = Query(0, ge=0, description="Número de resultados a pular"),
    fuzzy: bool = Query(True, description="Usar busca fuzzy (pg_trgm)"),
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """
    Busca mensagens com filtros avançados.
    
    Exemplos:
    - /messages/search?q=hello&channel_id=1
    - /messages/search?q=bug&author_id=2&after=2025-01-01T00:00:00Z
    - /messages/search?q=important&fuzzy=false&limit=20
    """
    messages, total = await message_search_service.search_messages(
        session,
        query=q,
        channel_id=channel_id,
        author_id=author_id,
        after_date=after,
        before_date=before,
        limit=limit,
        offset=offset,
        use_fuzzy=fuzzy
    )
    
    return {
        "messages": [MessageRead.model_validate(m) for m in messages],
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(messages)) < total
    }


@message_router.get("/mentions", response_model=dict)
async def get_mentions(
    channel_id: int | None = Query(None, description="ID do canal para filtrar"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> dict:
    """
    Busca mensagens que mencionam o usuário atual (@username).
    """
    messages, total = await message_search_service.search_by_mention(
        session,
        user_id=user.id,
        channel_id=channel_id,
        limit=limit,
        offset=offset
    )
    
    return {
        "messages": [MessageRead.model_validate(m) for m in messages],
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(messages)) < total
    }
