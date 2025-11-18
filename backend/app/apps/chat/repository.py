"""Data access helpers for chat domain."""
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Message


async def create_message(session: AsyncSession, message: Message) -> Message:
    session.add(message)
    await session.flush()
    
    # Recarregar com relacionamentos usando selectinload para evitar lazy loading
    stmt = (
        select(Message)
        .where(Message.id == message.id)
        .options(
            selectinload(Message.author),
            selectinload(Message.replied_message).selectinload(Message.author)
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def get_message_by_id(session: AsyncSession, message_id: int) -> Message | None:
    stmt = (
        select(Message)
        .where(Message.id == message_id)
        .options(
            selectinload(Message.author),
            selectinload(Message.replied_message).selectinload(Message.author)
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_message(session: AsyncSession, message: Message, content: str) -> Message:
    from datetime import datetime, timezone
    from .models import MessageEditHistory
    
    # Criar registro de histórico antes de atualizar
    history_entry = MessageEditHistory(
        message_id=message.id,
        old_content=message.content,
        edited_by=message.author_id,
        edited_at=datetime.now(timezone.utc)
    )
    session.add(history_entry)
    
    # Atualizar mensagem
    message.content = content
    message.edited_at = datetime.now(timezone.utc)
    message.edit_count += 1
    
    await session.flush()
    
    # Recarregar com relacionamentos usando selectinload
    stmt = (
        select(Message)
        .where(Message.id == message.id)
        .options(
            selectinload(Message.author),
            selectinload(Message.replied_message).selectinload(Message.author)
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def delete_message(session: AsyncSession, message: Message) -> None:
    await session.delete(message)
    await session.flush()


async def list_channel_messages(session: AsyncSession, channel_id: int, limit: int = 50) -> Iterable[Message]:
    stmt = (
        select(Message)
        .where(Message.channel_id == channel_id)
        .options(
            selectinload(Message.author),
            selectinload(Message.replied_message).selectinload(Message.author)
        )
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(reversed(result.scalars().all()))
