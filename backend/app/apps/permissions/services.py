"""Permission evaluation helpers."""
from typing import Iterable

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.models import User
from ..guilds.repository import get_membership


async def ensure_user_has_permission(
    session: AsyncSession,
    guild_id: int,
    user: User,
    required_permissions: Iterable[str],
) -> None:
    membership = await get_membership(session, guild_id, user.id)
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership required")

    # Placeholder: extend with actual role-based permission resolution
    if "guild:admin" in required_permissions and membership.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Owner role required")
