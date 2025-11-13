"""Data access helpers for chat domain."""
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Message


async def create_message(session: AsyncSession, message: Message) -> Message:
    session.add(message)
    await session.flush()
    await session.refresh(message, attribute_names=["author"])
    return message


async def get_message_by_id(session: AsyncSession, message_id: int) -> Message | None:
    stmt = select(Message).where(Message.id == message_id).options(selectinload(Message.author))
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_message(session: AsyncSession, message: Message, content: str) -> Message:
    from datetime import datetime
    message.content = content
    message.edited_at = datetime.utcnow()
    await session.flush()
    await session.refresh(message, attribute_names=["author"])
    return message


async def delete_message(session: AsyncSession, message: Message) -> None:
    await session.delete(message)
    await session.flush()


async def list_channel_messages(session: AsyncSession, channel_id: int, limit: int = 50) -> Iterable[Message]:
    stmt = (
        select(Message)
        .where(Message.channel_id == channel_id)
        .options(selectinload(Message.author))
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(reversed(result.scalars().all()))
