"""Serviço para gerenciamento de mensagens offline."""
import logging
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Message, OfflineMessage
from .schemas import MessageRead

logger = logging.getLogger(__name__)


class OfflineMessageService:
    """Serviço para gerenciar fila de mensagens de usuários offline."""

    @staticmethod
    async def get_pending_messages(
        session: AsyncSession,
        user_id: int
    ) -> list[Message]:
        """
        Busca todas as mensagens pendentes para um usuário.
        
        Args:
            session: Database session
            user_id: ID do usuário
            
        Returns:
            Lista de mensagens não entregues
        """
        stmt = (
            select(OfflineMessage)
            .where(
                OfflineMessage.user_id == user_id,
                OfflineMessage.delivered_at.is_(None)
            )
            .options(
                selectinload(OfflineMessage.message)
                .selectinload(Message.author),
                selectinload(OfflineMessage.message)
                .selectinload(Message.replied_message)
                .selectinload(Message.author)
            )
            .order_by(OfflineMessage.created_at.asc())
        )
        result = await session.execute(stmt)
        offline_msgs = result.scalars().all()
        
        messages = [om.message for om in offline_msgs]
        return messages

    @staticmethod
    async def mark_as_delivered(
        session: AsyncSession,
        user_id: int,
        message_ids: list[int] | None = None
    ) -> int:
        """
        Marca mensagens como entregues.
        
        Args:
            session: Database session
            user_id: ID do usuário
            message_ids: Lista de message_ids específicos ou None para marcar todos
            
        Returns:
            Número de mensagens marcadas como entregues
        """
        now = datetime.utcnow()
        
        if message_ids:
            stmt = (
                select(OfflineMessage)
                .where(
                    OfflineMessage.user_id == user_id,
                    OfflineMessage.message_id.in_(message_ids),
                    OfflineMessage.delivered_at.is_(None)
                )
            )
        else:
            stmt = (
                select(OfflineMessage)
                .where(
                    OfflineMessage.user_id == user_id,
                    OfflineMessage.delivered_at.is_(None)
                )
            )
        
        result = await session.execute(stmt)
        offline_msgs = result.scalars().all()
        
        count = 0
        for om in offline_msgs:
            om.delivered_at = now
            count += 1
        
        await session.flush()
        logger.info(f"Marked {count} offline messages as delivered for user {user_id}")
        
        return count

    @staticmethod
    async def cleanup_old_delivered(
        session: AsyncSession,
        days_old: int = 30
    ) -> int:
        """
        Remove mensagens offline já entregues há mais de X dias.
        
        Args:
            session: Database session
            days_old: Número de dias para considerar "antigas"
            
        Returns:
            Número de registros removidos
        """
        from datetime import timedelta
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)
        
        stmt = delete(OfflineMessage).where(
            OfflineMessage.delivered_at.isnot(None),
            OfflineMessage.delivered_at < cutoff_date
        )
        
        result = await session.execute(stmt)
        count = result.rowcount
        await session.flush()
        
        logger.info(f"Cleaned up {count} old delivered offline messages")
        return count

    @staticmethod
    async def get_pending_count(
        session: AsyncSession,
        user_id: int
    ) -> int:
        """
        Conta quantas mensagens pendentes um usuário tem.
        
        Args:
            session: Database session
            user_id: ID do usuário
            
        Returns:
            Número de mensagens pendentes
        """
        from sqlalchemy import func
        
        stmt = (
            select(func.count(OfflineMessage.id))
            .where(
                OfflineMessage.user_id == user_id,
                OfflineMessage.delivered_at.is_(None)
            )
        )
        result = await session.execute(stmt)
        count = result.scalar_one()
        return count


offline_message_service = OfflineMessageService()
