"""Webhook endpoints para receber eventos do Ion SFU."""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ....dependencies.database import get_db_session
from ...presence.services import presence_registry
from .. import repository
from ..crypto import crypto_service
from ..models import Message, MessageSignature, OfflineMessage
from ..schemas import MessageRead

router = APIRouter(prefix="/webhooks/ion", tags=["ion-webhooks"])
logger = logging.getLogger(__name__)


class MessageWebhookPayload(BaseModel):
    """Payload recebido do Ion SFU quando uma mensagem é enviada."""
    session_id: str  # channel_id
    user_id: int
    message: dict  # {content: str, timestamp: int}
    signature: str  # base64 encoded
    public_key_id: int


class MessageEditWebhookPayload(BaseModel):
    """Payload para edição de mensagem."""
    message_id: int
    user_id: int
    new_content: str
    signature: str
    public_key_id: int


class MessageDeleteWebhookPayload(BaseModel):
    """Payload para exclusão de mensagem."""
    message_id: int
    user_id: int
    signature: str
    public_key_id: int


@router.post("/message")
async def handle_message_webhook(
    payload: MessageWebhookPayload,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """
    Webhook chamado pelo Ion SFU quando uma mensagem é enviada via Data Channel.
    
    Fluxo:
    1. Ion SFU recebe mensagem via Data Channel
    2. Ion SFU faz broadcast para todos conectados (< 50ms)
    3. Ion SFU chama este webhook
    4. Backend verifica assinatura
    5. Backend persiste mensagem
    6. Backend enfileira para usuários offline
    """
    channel_id = int(payload.session_id)
    
    # 1. Verificar assinatura da mensagem
    is_valid, public_key = await crypto_service.verify_message_signature(
        session,
        payload.message,
        payload.signature,
        payload.public_key_id
    )
    
    if not is_valid or not public_key:
        logger.warning(
            f"Invalid signature for message from user {payload.user_id} "
            f"in channel {channel_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid message signature"
        )
    
    # 2. Verificar se public_key pertence ao user_id
    if public_key.user_id != payload.user_id:
        logger.warning(
            f"Public key {payload.public_key_id} does not belong to user {payload.user_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public key does not match user"
        )
    
    # 3. Criar mensagem no banco de dados
    message = Message(
        channel_id=channel_id,
        author_id=payload.user_id,
        content=payload.message['content'],
        created_at=datetime.fromtimestamp(payload.message['timestamp'] / 1000),
        signature_verified=True
    )
    message = await repository.create_message(session, message)
    
    # 4. Salvar assinatura
    signature_record = MessageSignature(
        message_id=message.id,
        signature=payload.signature.encode('utf-8'),  # Store as bytes
        public_key_id=payload.public_key_id,
        operation='create',
        verified=True
    )
    session.add(signature_record)
    
    # 5. Enfileirar para usuários offline
    await _enqueue_for_offline_users(session, channel_id, message)
    
    await session.commit()
    await session.refresh(message, attribute_names=["author"])
    
    logger.info(f"Message {message.id} persisted from webhook (channel {channel_id})")
    
    return {
        "status": "ok",
        "message_id": message.id,
        "signature_verified": True
    }


@router.patch("/message/{message_id}")
async def handle_message_edit_webhook(
    message_id: int,
    payload: MessageEditWebhookPayload,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Webhook para edição de mensagem."""
    # 1. Buscar mensagem original
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    # 2. Verificar se usuário é o autor
    if message.author_id != payload.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only author can edit message"
        )
    
    # 3. Criar dados da operação de edição
    edit_data = {
        'message_id': message_id,
        'new_content': payload.new_content,
        'timestamp': int(datetime.utcnow().timestamp() * 1000)
    }
    
    # 4. Verificar assinatura
    is_valid, public_key = await crypto_service.verify_message_signature(
        session,
        edit_data,
        payload.signature,
        payload.public_key_id
    )
    
    if not is_valid or not public_key or public_key.user_id != payload.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid edit signature"
        )
    
    # 5. Atualizar mensagem
    message = await repository.update_message(session, message, payload.new_content)
    
    # 6. Salvar assinatura da edição
    signature_record = MessageSignature(
        message_id=message.id,
        signature=payload.signature.encode('utf-8'),
        public_key_id=payload.public_key_id,
        operation='edit',
        verified=True
    )
    session.add(signature_record)
    
    await session.commit()
    await session.refresh(message, attribute_names=["author"])
    
    logger.info(f"Message {message.id} edited via webhook")
    
    return {
        "status": "ok",
        "message_id": message.id,
        "edited": True
    }


@router.delete("/message/{message_id}")
async def handle_message_delete_webhook(
    message_id: int,
    payload: MessageDeleteWebhookPayload,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Webhook para exclusão (soft delete) de mensagem."""
    # 1. Buscar mensagem
    message = await repository.get_message_by_id(session, message_id)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    # 2. Verificar se usuário é o autor
    if message.author_id != payload.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only author can delete message"
        )
    
    # 3. Criar dados da operação de exclusão
    delete_data = {
        'message_id': message_id,
        'timestamp': int(datetime.utcnow().timestamp() * 1000)
    }
    
    # 4. Verificar assinatura
    is_valid, public_key = await crypto_service.verify_message_signature(
        session,
        delete_data,
        payload.signature,
        payload.public_key_id
    )
    
    if not is_valid or not public_key or public_key.user_id != payload.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid delete signature"
        )
    
    # 5. Soft delete da mensagem
    message.deleted_at = datetime.utcnow()
    message.content = "[Mensagem deletada]"
    
    # 6. Salvar assinatura da exclusão
    signature_record = MessageSignature(
        message_id=message.id,
        signature=payload.signature.encode('utf-8'),
        public_key_id=payload.public_key_id,
        operation='delete',
        verified=True
    )
    session.add(signature_record)
    
    await session.commit()
    
    logger.info(f"Message {message.id} deleted via webhook")
    
    return {
        "status": "ok",
        "message_id": message.id,
        "deleted": True
    }


async def _enqueue_for_offline_users(
    session: AsyncSession,
    channel_id: int,
    message: Message
) -> None:
    """
    Enfileira mensagem para usuários offline do canal.
    
    Args:
        session: Database session
        channel_id: ID do canal
        message: Mensagem a ser enfileirada
    """
    # Buscar guild_id do canal
    from ...guilds import services as guild_services
    channel = await guild_services.get_channel(session, channel_id)
    
    # Buscar todos os membros da guild
    from ...guilds import repository as guild_repository
    memberships = await guild_repository.list_guild_members(session, channel.guild_id)
    
    # Verificar quais estão offline
    for membership in memberships:
        user_id = membership.user_id
        
        # Pular o autor da mensagem
        if user_id == message.author_id:
            continue
        
        # Verificar se usuário está online
        is_online = presence_registry.is_user_online(channel.guild_id, user_id)
        
        if not is_online:
            # Enfileirar mensagem
            offline_msg = OfflineMessage(
                user_id=user_id,
                message_id=message.id
            )
            session.add(offline_msg)
    
    await session.flush()
