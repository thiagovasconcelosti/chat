"""Chat message related database models."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...core.models import Base


class Message(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channel.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    content: Mapped[str] = mapped_column(String(4000), nullable=False)
    reply_to_id: Mapped[int | None] = mapped_column(ForeignKey("message.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    edit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    signature_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    channel = relationship("Channel", back_populates="messages")
    author = relationship("User", back_populates="messages")
    replied_message = relationship("Message", remote_side=[id], foreign_keys=[reply_to_id], backref="replies")
    signatures = relationship("MessageSignature", back_populates="message", cascade="all, delete-orphan")
    edit_history = relationship("MessageEditHistory", back_populates="message", cascade="all, delete-orphan")


class MessageSignature(Base):
    """Assinatura digital de mensagens para garantir irretratabilidade."""
    __tablename__ = "message_signature"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("message.id", ondelete="CASCADE"), nullable=False, index=True)
    signature: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    public_key_id: Mapped[int] = mapped_column(ForeignKey("user_public_key.id", ondelete="CASCADE"), nullable=False)
    operation: Mapped[str] = mapped_column(String(20), nullable=False)  # 'create', 'edit', 'delete'
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    message = relationship("Message", back_populates="signatures")
    public_key = relationship("UserPublicKey", back_populates="signatures")


class UserPublicKey(Base):
    """Chaves públicas Ed25519 dos usuários para verificação de assinaturas."""
    __tablename__ = "user_public_key"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    public_key: Mapped[bytes] = mapped_column(LargeBinary(32), nullable=False, unique=True)
    key_type: Mapped[str] = mapped_column(String(20), default="ed25519", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="public_keys")
    signatures = relationship("MessageSignature", back_populates="public_key")


class OfflineMessage(Base):
    """Fila de mensagens para usuários offline."""
    __tablename__ = "offline_message"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("message.id", ondelete="CASCADE"), nullable=False, index=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User")
    message = relationship("Message")


class MessageEditHistory(Base):
    """Histórico de edições de mensagens para auditoria."""
    __tablename__ = "message_edit_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("message.id", ondelete="CASCADE"), nullable=False, index=True)
    old_content: Mapped[str] = mapped_column(String(4000), nullable=False)
    edited_by: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    edited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    message = relationship("Message", back_populates="edit_history")
    editor = relationship("User")

