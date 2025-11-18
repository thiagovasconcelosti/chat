"""Pydantic schemas for chat domain."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from ...core.sanitizer import content_sanitizer


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    reply_to_id: int | None = None

    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """
        Valida e sanitiza o conteúdo da mensagem.
        
        Permite qualquer conteúdo (código, HTML, etc) mas escapa HTML entities
        para proteção adicional no backend (defesa em profundidade).
        """
        # Sanitizar usando o sanitizer centralizado
        # Isso irá escapar HTML entities: < vira &lt;, > vira &gt;, etc
        sanitized = content_sanitizer.sanitize_text_preserve_formatting(v)
        
        # Log se contém padrões suspeitos (não bloqueia, apenas monitora)
        if content_sanitizer.contains_suspicious_patterns(v):
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Message contains code/HTML patterns (allowed): {v[:100]}...")
        
        return sanitized

    @field_validator('reply_to_id')
    @classmethod
    def validate_reply_to_id(cls, v: int | None) -> int | None:
        """Valida reply_to_id."""
        if v is not None and v <= 0:
            raise ValueError('reply_to_id deve ser um inteiro positivo')
        return v


class MessageUpdate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)

    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """
        Valida e sanitiza o conteúdo da mensagem.
        
        Permite qualquer conteúdo mas escapa HTML entities.
        """
        sanitized = content_sanitizer.sanitize_text_preserve_formatting(v)
        
        if content_sanitizer.contains_suspicious_patterns(v):
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Message edit contains code/HTML patterns (allowed): {v[:100]}...")
        
        return sanitized


class MessageCreateInternal(BaseModel):
    channel_id: int
    content: str
    reply_to_id: int | None = None


class AuthorRead(BaseModel):
    """Nested schema for message author."""
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True


class RepliedMessageRead(BaseModel):
    """Nested schema for replied message (minimal info)."""
    id: int
    author_id: int
    content: str
    created_at: datetime
    author: AuthorRead | None = None

    class Config:
        from_attributes = True


class MessageRead(BaseModel):
    id: int
    channel_id: int
    author_id: int
    content: str
    reply_to_id: int | None = None
    created_at: datetime
    edited_at: datetime | None = None
    edit_count: int = 0
    author: AuthorRead | None = None
    replied_message: RepliedMessageRead | None = None

    class Config:
        from_attributes = True
