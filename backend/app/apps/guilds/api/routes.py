"""Guild management API endpoints."""
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ....dependencies.auth import get_current_user
from ....dependencies.database import get_db_session
from .. import services
from ..schemas import ChannelCreate, ChannelRead, GuildCreate, GuildRead

router = APIRouter(prefix="/guilds", tags=["guilds"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=GuildRead, status_code=status.HTTP_201_CREATED)
async def create_guild(
    payload: GuildCreate,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> GuildRead:
    try:
        guild = await services.create_guild(session, payload, user)
        await session.refresh(guild, attribute_names=["channels"])
        await session.commit()
        return GuildRead.model_validate(guild)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error creating guild")
        raise HTTPException(status_code=500, detail=f"Failed to create guild: {str(e)}")


@router.get("/", response_model=list[GuildRead])
async def list_guilds(
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> list[GuildRead]:
    try:
        logger.info(f"Fetching guilds for user_id={user.id}")
        guilds = await services.list_user_guilds(session, user)
        logger.info(f"Found {len(guilds)} guilds for user_id={user.id}")
        result = [GuildRead.model_validate(guild) for guild in guilds]
        logger.info(f"Serialized {len(result)} guilds successfully")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error listing guilds")
        raise HTTPException(status_code=500, detail=f"Failed to list guilds: {str(e)}")


@router.post("/channels", response_model=ChannelRead, status_code=status.HTTP_201_CREATED)
async def create_channel(
    payload: ChannelCreate,
    session: AsyncSession = Depends(get_db_session),
    user=Depends(get_current_user),
) -> ChannelRead:
    channel = await services.create_channel(session, payload, user)
    await session.commit()
    return ChannelRead.model_validate(channel)