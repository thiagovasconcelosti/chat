"""Database utilities for SQLAlchemy session management."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Iterator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings

_settings = get_settings()

# Use PostgreSQL if DATABASE_URL is set in settings, otherwise fallback to SQLite
DATABASE_URL = _settings.database_url or ""

print(f"🔧 DATABASE_URL from settings: {DATABASE_URL}")

if DATABASE_URL:
    # PostgreSQL (production/docker)
    ASYNC_DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    SYNC_DATABASE_URL = DATABASE_URL
    print(f"✅ Using PostgreSQL: {ASYNC_DATABASE_URL}")
else:
    # SQLite (fallback for local development without Docker)
    db_path = Path(_settings.sqlite_db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    ASYNC_DATABASE_URL = f"sqlite+aiosqlite:///{db_path}"
    SYNC_DATABASE_URL = f"sqlite:///{db_path}"
    print(f"⚠️  Using SQLite (fallback): {ASYNC_DATABASE_URL}")

# Create engines based on database type
if "postgresql" in ASYNC_DATABASE_URL:
    # PostgreSQL configuration
    async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=False, future=True, pool_pre_ping=True)
    async_session_factory = async_sessionmaker(async_engine, expire_on_commit=False)
    
    sync_engine = create_engine(SYNC_DATABASE_URL, pool_pre_ping=True)
    sync_session_factory = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)
else:
    # SQLite configuration
    async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=False, future=True)
    async_session_factory = async_sessionmaker(async_engine, expire_on_commit=False)
    
    sync_engine = create_engine(
        SYNC_DATABASE_URL,
        connect_args={"check_same_thread": False},
    )
    sync_session_factory = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)


def get_sync_session() -> Iterator[Session]:
    with sync_session_factory() as session:
        yield session


@asynccontextmanager
async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        yield session
