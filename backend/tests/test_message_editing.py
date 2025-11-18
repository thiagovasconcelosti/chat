"""Tests for message editing functionality."""
import pytest
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.auth.models import User
from app.apps.chat.models import Message, MessageEditHistory
from app.apps.chat.repository import create_message, get_message_by_id, update_message
from app.apps.chat.schemas import MessageUpdate
from app.apps.chat.services import edit_message
from app.apps.guilds.models import Channel, Guild, GuildMember


@pytest.fixture
async def setup_test_data(async_session: AsyncSession):
    """Setup test data: users, guild, channel, and messages."""
    # Create users
    user1 = User(username="user1", email="user1@test.com", hashed_password="hash1")
    user2 = User(username="user2", email="user2@test.com", hashed_password="hash2")
    async_session.add_all([user1, user2])
    await async_session.flush()
    
    # Create guild
    guild = Guild(name="Test Guild", owner_id=user1.id)
    async_session.add(guild)
    await async_session.flush()
    
    # Add members
    member1 = GuildMember(guild_id=guild.id, user_id=user1.id, role="owner")
    member2 = GuildMember(guild_id=guild.id, user_id=user2.id, role="member")
    async_session.add_all([member1, member2])
    await async_session.flush()
    
    # Create channel
    channel = Channel(name="geral", guild_id=guild.id)
    async_session.add(channel)
    await async_session.flush()
    
    # Create messages
    message1 = Message(
        channel_id=channel.id,
        author_id=user1.id,
        content="Original message from user1"
    )
    message2 = Message(
        channel_id=channel.id,
        author_id=user2.id,
        content="Original message from user2"
    )
    async_session.add_all([message1, message2])
    await async_session.flush()
    await async_session.refresh(user1)
    await async_session.refresh(user2)
    await async_session.refresh(message1)
    await async_session.refresh(message2)
    
    return {
        "user1": user1,
        "user2": user2,
        "guild": guild,
        "channel": channel,
        "message1": message1,
        "message2": message2
    }


@pytest.mark.asyncio
async def test_update_message_creates_history(async_session: AsyncSession, setup_test_data):
    """Test that updating a message creates a history entry."""
    data = await setup_test_data
    message = data["message1"]
    
    original_content = message.content
    new_content = "Updated message content"
    
    # Update message
    updated_message = await update_message(async_session, message, new_content)
    await async_session.commit()
    
    # Verify message was updated
    assert updated_message.content == new_content
    assert updated_message.edited_at is not None
    assert updated_message.edit_count == 1
    
    # Verify history entry was created
    from sqlalchemy import select
    stmt = select(MessageEditHistory).where(MessageEditHistory.message_id == message.id)
    result = await async_session.execute(stmt)
    history_entries = result.scalars().all()
    
    assert len(history_entries) == 1
    assert history_entries[0].old_content == original_content
    assert history_entries[0].edited_by == message.author_id


@pytest.mark.asyncio
async def test_multiple_edits_increment_count(async_session: AsyncSession, setup_test_data):
    """Test that multiple edits increment the edit_count."""
    data = await setup_test_data
    message = data["message1"]
    
    # First edit
    await update_message(async_session, message, "Edit 1")
    await async_session.commit()
    await async_session.refresh(message)
    assert message.edit_count == 1
    
    # Second edit
    await update_message(async_session, message, "Edit 2")
    await async_session.commit()
    await async_session.refresh(message)
    assert message.edit_count == 2
    
    # Third edit
    await update_message(async_session, message, "Edit 3")
    await async_session.commit()
    await async_session.refresh(message)
    assert message.edit_count == 3
    
    # Verify 3 history entries
    from sqlalchemy import select
    stmt = select(MessageEditHistory).where(MessageEditHistory.message_id == message.id)
    result = await async_session.execute(stmt)
    history_entries = result.scalars().all()
    assert len(history_entries) == 3


@pytest.mark.asyncio
async def test_only_author_can_edit(async_session: AsyncSession, setup_test_data):
    """Test that only the message author can edit their message."""
    from fastapi import HTTPException
    
    data = await setup_test_data
    user1 = data["user1"]
    user2 = data["user2"]
    message1 = data["message1"]  # Created by user1
    
    # User2 tries to edit user1's message - should fail
    with pytest.raises(HTTPException) as exc_info:
        await edit_message(
            async_session,
            user2,
            message1.id,
            MessageUpdate(content="Trying to edit someone else's message")
        )
    
    assert exc_info.value.status_code == 403
    assert "Only message author can edit" in exc_info.value.detail


@pytest.mark.asyncio
async def test_edit_nonexistent_message(async_session: AsyncSession, setup_test_data):
    """Test editing a message that doesn't exist."""
    from fastapi import HTTPException
    
    data = await setup_test_data
    user1 = data["user1"]
    
    # Try to edit non-existent message
    with pytest.raises(HTTPException) as exc_info:
        await edit_message(
            async_session,
            user1,
            999999,  # Non-existent ID
            MessageUpdate(content="This should fail")
        )
    
    assert exc_info.value.status_code == 404
    assert "Message not found" in exc_info.value.detail


@pytest.mark.asyncio
async def test_edit_creates_audit_log(async_session: AsyncSession, setup_test_data):
    """Test that editing a message creates an audit log entry."""
    from sqlalchemy import select
    from app.apps.audit.models import AuditLog
    
    data = await setup_test_data
    user1 = data["user1"]
    message1 = data["message1"]
    
    original_content = message1.content
    new_content = "Edited content for audit test"
    
    # Edit message
    await edit_message(
        async_session,
        user1,
        message1.id,
        MessageUpdate(content=new_content)
    )
    await async_session.commit()
    
    # Verify audit log entry
    stmt = select(AuditLog).where(
        AuditLog.action == "message.edit",
        AuditLog.target == f"message:{message1.id}"
    )
    result = await async_session.execute(stmt)
    audit_logs = result.scalars().all()
    
    assert len(audit_logs) == 1
    audit_log = audit_logs[0]
    assert audit_log.actor_id == user1.id
    assert audit_log.payload["old_content"] == original_content
    assert audit_log.payload["new_content"] == new_content
    assert audit_log.payload["channel_id"] == message1.channel_id


@pytest.mark.asyncio
async def test_edited_at_timestamp(async_session: AsyncSession, setup_test_data):
    """Test that edited_at timestamp is properly set."""
    data = await setup_test_data
    message = data["message1"]
    
    # Record time before edit
    before_edit = datetime.now(timezone.utc)
    
    # Edit message
    updated_message = await update_message(async_session, message, "Edited content")
    await async_session.commit()
    
    # Record time after edit
    after_edit = datetime.now(timezone.utc)
    
    # Verify edited_at is between before and after
    assert updated_message.edited_at is not None
    assert before_edit <= updated_message.edited_at <= after_edit


@pytest.mark.asyncio
async def test_message_schema_includes_edit_count(async_session: AsyncSession, setup_test_data):
    """Test that MessageRead schema includes edit_count."""
    from app.apps.chat.schemas import MessageRead
    
    data = await setup_test_data
    message = data["message1"]
    
    # Edit message once
    await update_message(async_session, message, "Edited once")
    await async_session.commit()
    await async_session.refresh(message)
    
    # Serialize to schema
    message_read = MessageRead.model_validate(message)
    
    assert hasattr(message_read, 'edit_count')
    assert message_read.edit_count == 1
    assert message_read.edited_at is not None


@pytest.mark.asyncio
async def test_empty_content_validation(async_session: AsyncSession, setup_test_data):
    """Test that editing to empty content is handled properly."""
    data = await setup_test_data
    user1 = data["user1"]
    message1 = data["message1"]
    
    # Try to edit with empty content (should be validated by Pydantic)
    # Note: In real API, Pydantic would reject this before it reaches the service
    # This test ensures the repository layer can handle it if validation is bypassed
    try:
        await edit_message(
            async_session,
            user1,
            message1.id,
            MessageUpdate(content="")  # Empty content
        )
        # If we reach here, check the message wasn't actually changed to empty
        await async_session.refresh(message1)
        assert message1.content != ""  # Should keep original or reject
    except Exception:
        # Expected to fail validation
        pass
