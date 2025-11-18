"""Auth API endpoints."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ....dependencies.auth import get_current_user
from ....dependencies.database import get_db_session
from .. import services
from ..models import User
from ..schemas import LoginResponse, RefreshRequest, TokenPair, UserCreate, UserLogin, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: UserCreate,
    session: AsyncSession = Depends(get_db_session),
) -> UserRead:
    user = await services.register_user(session, payload)
    await session.commit()
    return UserRead.model_validate(user)


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: UserLogin,
    session: AsyncSession = Depends(get_db_session),
) -> LoginResponse:
    user = await services.authenticate(session, payload.email, payload.password)
    tokens = await services.create_token_pair(session, user)
    await session.commit()
    
    # Retornar tokens + dados do usuário
    return LoginResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_type=tokens.token_type,
        expires_in=tokens.expires_in,
        user=UserRead.model_validate(user)
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(
    payload: RefreshRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenPair:
    tokens = await services.rotate_refresh_token(session, payload.refresh_token)
    await session.commit()
    return tokens


@router.get("/me", response_model=UserRead)
async def current_user(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(user)


@router.post("/public-key", status_code=status.HTTP_201_CREATED)
async def register_public_key(
    payload: dict,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict:
    """Register user's Ed25519 public key for message signing."""
    from ...chat.crypto import crypto_service
    
    public_key_b64 = payload.get("public_key")
    if not public_key_b64:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing 'public_key' field"
        )
    
    # Register public key (deactivates old keys automatically)
    key = await crypto_service.register_public_key(
        session,
        user.id,
        public_key_b64
    )
    await session.commit()
    
    return {
        "id": key.id,
        "user_id": user.id,
        "public_key": key.public_key,
        "created_at": key.created_at.isoformat()
    }
