"""FastAPI dependencies for database sessions."""
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_async_session


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with get_async_session() as session:
        yield session
