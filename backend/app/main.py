"""FastAPI application entrypoint."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .apps.auth.api.routes import router as auth_router
from .apps.chat.api.routes import message_router, router as chat_router
from .apps.chat.api.webhooks import router as ion_webhook_router
from .apps.chat.api.websocket import router as chat_ws_router
from .apps.guilds.api.routes import router as guild_router
from .apps.media.api.routes import router as media_router
from .core.config import get_settings
from .core.database import async_engine
from .core.models import Base

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CustomCORSMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Handle preflight requests
        if request.method == "OPTIONS":
            return JSONResponse(
                content={},
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "*",
                    "Access-Control-Allow-Headers": "*",
                    "Access-Control-Max-Age": "3600",
                },
            )
        
        # Process the request
        response = await call_next(request)
        
        # Add CORS headers to response
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "*"
        
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    # Add custom CORS middleware to handle PyWebview file:// origin
    app.add_middleware(CustomCORSMiddleware)

    # Also add standard CORS middleware as backup
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        logger.info(f"{request.method} {request.url.path}")
        try:
            response = await call_next(request)
            logger.info(f"{request.method} {request.url.path} - {response.status_code}")
            return response
        except Exception as e:
            logger.exception(f"Error processing {request.method} {request.url.path}")
            return JSONResponse(
                status_code=500,
                content={"detail": f"Internal server error: {str(e)}"}
            )

    app.include_router(auth_router)
    app.include_router(guild_router)
    app.include_router(chat_router)
    app.include_router(message_router)
    app.include_router(ion_webhook_router)
    app.include_router(media_router)
    app.include_router(chat_ws_router)

    @app.get("/healthz")
    async def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health")
    async def health_check() -> dict:
        """Comprehensive health check for all services."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import AsyncSession
        from .dependencies.database import get_db_session
        import httpx
        
        health_status = {
            "status": "healthy",
            "services": {}
        }
        
        # Check database
        try:
            async for session in get_db_session():
                await session.execute(text("SELECT 1"))
                health_status["services"]["database"] = "healthy"
                break
        except Exception as e:
            health_status["services"]["database"] = f"unhealthy: {str(e)}"
            health_status["status"] = "degraded"
        
        # Check Ion SFU
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(f"{settings.ION_SFU_URL}/health")
                if response.status_code == 200:
                    health_status["services"]["ion_sfu"] = "healthy"
                else:
                    health_status["services"]["ion_sfu"] = f"unhealthy: HTTP {response.status_code}"
                    health_status["status"] = "degraded"
        except Exception as e:
            health_status["services"]["ion_sfu"] = f"unreachable: {str(e)}"
            health_status["status"] = "degraded"
        
        return health_status

    return app


app = create_app()
