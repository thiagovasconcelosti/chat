"""Application configuration settings."""
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


# Get the project root directory (3 levels up from this file)
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "SuperChatChat"
    environment: str = "development"
    secret_key: str = "change-me"
    access_token_expires_in: int = 900
    refresh_token_expires_in: int = 60 * 60 * 24 * 14
    database_url: Optional[str] = None
    sqlite_db_path: Path = Path("data") / "chat.db"
    ion_sfu_url: str = "http://localhost:5551"
    ion_sfu_api_key: Optional[str] = None
    
    # WebSocket configuration
    websocket_timeout: int = 300  # 5 minutos de timeout
    websocket_ping_interval: int = 45  # Enviar ping a cada 45 segundos
    websocket_ping_timeout: int = 10  # Timeout de 10 segundos para pong

    @property
    def cors_origins(self) -> List[str]:
        """Return CORS origins - allow all in development."""
        if self.environment == "development":
            return ["*"]
        return []  # Configure specific origins in production


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
