"""Domain services for chat messaging."""
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.models import User
from ..guilds import repository as guild_repository
from ..guilds import services as guild_services
from . import repository
from .models import Message
from .schemas import MessageCreateInternal, MessageUpdate

# Limite de tempo para edição/exclusão de mensagens (em minutos)
MESSAGE_EDIT_TIME_LIMIT = 10


async def send_message(session: AsyncSession, user: User, payload: MessageCreateInternal) -> Message:
    channel = await guild_services.get_channel(session, payload.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    
    # Validate reply_to_id if provided
    if payload.reply_to_id:
        replied_msg = await repository.get_message_by_id(session, payload.reply_to_id)
        if not replied_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Replied message not found")
        if replied_msg.channel_id != payload.channel_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot reply to message from different channel")
    
    message = Message(
        channel_id=channel.id, 
        author_id=user.id, 
        content=payload.content,
        reply_to_id=payload.reply_to_id
    )
    return await repository.create_message(session, message)


async def fetch_recent_messages(session: AsyncSession, user: User, channel_id: int) -> list[Message]:
    channel = await guild_services.get_channel(session, channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    messages = await repository.list_channel_messages(session, channel_id)
    return list(messages)


async def edit_message(session: AsyncSession, user: User, message_id: int, payload: MessageUpdate) -> Message:
    from ..audit import services as audit_services
    
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    
    # Only author can edit their own messages
    if message.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only message author can edit")
    
    # Check time limit for editing (10 minutes)
    time_since_creation = datetime.now(timezone.utc) - message.created_at
    if time_since_creation > timedelta(minutes=MESSAGE_EDIT_TIME_LIMIT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot edit messages older than {MESSAGE_EDIT_TIME_LIMIT} minutes"
        )
    
    # Verify user is still member of the guild
    channel = await guild_services.get_channel(session, message.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    
    # Store old content for audit
    old_content = message.content
    
    # Update message
    updated_message = await repository.update_message(session, message, payload.content)
    
    # Record audit event
    await audit_services.record_audit_event(
        session,
        actor_id=user.id,
        action="message.edit",
        target=f"message:{message_id}",
        payload={
            "channel_id": message.channel_id,
            "old_content": old_content,
            "new_content": payload.content,
            "edit_count": updated_message.edit_count
        }
    )
    
    return updated_message


async def delete_message(session: AsyncSession, user: User, message_id: int) -> None:
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    
    # Only author can delete their own messages
    if message.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only message author can delete")
    
    # Check time limit for deletion (10 minutes)
    time_since_creation = datetime.now(timezone.utc) - message.created_at
    if time_since_creation > timedelta(minutes=MESSAGE_EDIT_TIME_LIMIT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot delete messages older than {MESSAGE_EDIT_TIME_LIMIT} minutes"
        )
    
    # Verify user is still member of the guild
    channel = await guild_services.get_channel(session, message.channel_id)
    membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not a member of channel guild")
    
    await repository.delete_message(session, message)
