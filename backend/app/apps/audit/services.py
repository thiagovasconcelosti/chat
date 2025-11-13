"""Audit trail service helpers."""
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AuditLog


async def record_audit_event(session: AsyncSession, actor_id: int | None, action: str, target: str, payload: dict) -> AuditLog:
    log = AuditLog(actor_id=actor_id, action=action, target=target, payload=payload)
    session.add(log)
    await session.flush()
    await session.refresh(log)
    return log
