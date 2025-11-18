"""Serviço de busca de mensagens com suporte a full-text search."""
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Message


class MessageSearchService:
    """Serviço para busca avançada de mensagens."""

    @staticmethod
    async def search_messages(
        session: AsyncSession,
        query: str,
        channel_id: int | None = None,
        author_id: int | None = None,
        after_date: datetime | None = None,
        before_date: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
        use_fuzzy: bool = True
    ) -> tuple[list[Message], int]:
        """
        Busca mensagens com filtros avançados.
        
        Args:
            session: Database session
            query: Texto a buscar no conteúdo das mensagens
            channel_id: Filtrar por canal específico
            author_id: Filtrar por autor específico
            after_date: Mensagens após esta data
            before_date: Mensagens antes desta data
            limit: Número máximo de resultados
            offset: Número de resultados a pular (paginação)
            use_fuzzy: Usar busca fuzzy com pg_trgm (similaridade)
            
        Returns:
            Tupla (lista de mensagens, total de resultados)
        """
        # Construir filtros
        filters = [Message.deleted_at.is_(None)]  # Não mostrar mensagens deletadas
        
        if channel_id:
            filters.append(Message.channel_id == channel_id)
        
        if author_id:
            filters.append(Message.author_id == author_id)
        
        if after_date:
            filters.append(Message.created_at >= after_date)
        
        if before_date:
            filters.append(Message.created_at <= before_date)
        
        # Busca de texto
        if query:
            if use_fuzzy:
                # Busca fuzzy com pg_trgm (similaridade)
                # Requer: CREATE EXTENSION pg_trgm;
                # % é o operador de similaridade do pg_trgm
                filters.append(Message.content.op('%')(query))
            else:
                # Busca exata com ILIKE
                filters.append(Message.content.ilike(f'%{query}%'))
        
        # Query principal
        stmt = (
            select(Message)
            .where(and_(*filters))
            .options(
                selectinload(Message.author),
                selectinload(Message.replied_message).selectinload(Message.author)
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        result = await session.execute(stmt)
        messages = list(result.scalars().all())
        
        # Contar total de resultados
        count_stmt = (
            select(func.count(Message.id))
            .where(and_(*filters))
        )
        count_result = await session.execute(count_stmt)
        total = count_result.scalar_one()
        
        return messages, total

    @staticmethod
    async def search_by_mention(
        session: AsyncSession,
        user_id: int,
        channel_id: int | None = None,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[list[Message], int]:
        """
        Busca mensagens que mencionam um usuário específico.
        Procura por @username ou @user_id no conteúdo.
        
        Args:
            session: Database session
            user_id: ID do usuário mencionado
            channel_id: Filtrar por canal (opcional)
            limit: Número máximo de resultados
            offset: Número de resultados a pular
            
        Returns:
            Tupla (lista de mensagens, total de resultados)
        """
        # Buscar username do usuário
        from ..auth.models import User
        user = await session.get(User, user_id)
        if not user:
            return [], 0
        
        filters = [
            Message.deleted_at.is_(None),
            or_(
                Message.content.ilike(f'%@{user.username}%'),
                Message.content.ilike(f'%@{user_id}%')
            )
        ]
        
        if channel_id:
            filters.append(Message.channel_id == channel_id)
        
        stmt = (
            select(Message)
            .where(and_(*filters))
            .options(
                selectinload(Message.author),
                selectinload(Message.replied_message).selectinload(Message.author)
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        result = await session.execute(stmt)
        messages = list(result.scalars().all())
        
        # Contar total
        count_stmt = select(func.count(Message.id)).where(and_(*filters))
        count_result = await session.execute(count_stmt)
        total = count_result.scalar_one()
        
        return messages, total


message_search_service = MessageSearchService()
