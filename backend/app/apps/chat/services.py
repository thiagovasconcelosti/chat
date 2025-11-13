"""Domain services for chat messaging."""
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.models import User
from ..guilds import repository as guild_repository
from ..guilds import services as guild_services
from . import repository
from .models import Message
from .schemas import MessageCreateInternal, MessageUpdate


async def send_message(session: AsyncSession, user: User, payload: MessageCreateInternal) -> Message:
    channel = await guild_services.get_channel(session, payload.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    message = Message(channel_id=channel.id, author_id=user.id, content=payload.content)
    return await repository.create_message(session, message)


async def fetch_recent_messages(session: AsyncSession, user: User, channel_id: int) -> list[Message]:
    channel = await guild_services.get_channel(session, channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    messages = await repository.list_channel_messages(session, channel_id)
    return list(messages)


async def edit_message(session: AsyncSession, user: User, message_id: int, payload: MessageUpdate) -> Message:
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    
    # Only author can edit their own messages
    if message.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only message author can edit")
    
    # Verify user is still member of the guild
    channel = await guild_services.get_channel(session, message.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    
    return await repository.update_message(session, message, payload.content)


async def delete_message(session: AsyncSession, user: User, message_id: int) -> None:
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    
    # Only author can delete their own messages
    if message.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only message author can delete")
    
    # Verify user is still member of the guild
    channel = await guild_services.get_channel(session, message.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    
    await repository.delete_message(session, message)
