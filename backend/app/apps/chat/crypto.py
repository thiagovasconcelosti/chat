"""Cryptographic services for message signatures using Ed25519."""
import base64
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import MessageSignature, UserPublicKey


class CryptoService:
    """Service for handling Ed25519 message signatures."""

    @staticmethod
    def hash_message(message_data: dict[str, Any]) -> bytes:
        """
        Create a deterministic hash of message data.
        
        Args:
            message_data: Dictionary containing message content and metadata
            
        Returns:
            SHA-256 hash of the message
        """
        # Sort keys for deterministic hashing
        message_json = json.dumps(message_data, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(message_json.encode('utf-8')).digest()

    @staticmethod
    async def get_active_public_key(session: AsyncSession, user_id: int) -> UserPublicKey | None:
        """
        Get the active public key for a user.
        
        Args:
            session: Database session
            user_id: ID of the user
            
        Returns:
            UserPublicKey if found and active, None otherwise
        """
        stmt = (
            select(UserPublicKey)
            .where(
                UserPublicKey.user_id == user_id,
                UserPublicKey.is_active == True,
                UserPublicKey.revoked_at.is_(None)
            )
            .order_by(UserPublicKey.created_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_public_key_by_id(session: AsyncSession, key_id: int) -> UserPublicKey | None:
        """
        Get a public key by its ID.
        
        Args:
            session: Database session
            key_id: ID of the public key
            
        Returns:
            UserPublicKey if found, None otherwise
        """
        result = await session.get(UserPublicKey, key_id)
        return result

    @staticmethod
    def verify_signature(
        public_key_bytes: bytes,
        message_hash: bytes,
        signature_bytes: bytes
    ) -> bool:
        """
        Verify an Ed25519 signature.
        
        Args:
            public_key_bytes: 32-byte Ed25519 public key
            message_hash: Hash of the message to verify
            signature_bytes: 64-byte signature
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            public_key = ed25519.Ed25519PublicKey.from_public_bytes(public_key_bytes)
            public_key.verify(signature_bytes, message_hash)
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    @staticmethod
    async def verify_message_signature(
        session: AsyncSession,
        message_data: dict[str, Any],
        signature_b64: str,
        public_key_id: int
    ) -> tuple[bool, UserPublicKey | None]:
        """
        Verify a message signature against a public key.
        
        Args:
            session: Database session
            message_data: Message content and metadata
            signature_b64: Base64-encoded signature
            public_key_id: ID of the public key to verify against
            
        Returns:
            Tuple of (is_valid, public_key)
        """
        # Get public key
        public_key = await CryptoService.get_public_key_by_id(session, public_key_id)
        if not public_key or not public_key.is_active or public_key.revoked_at:
            return False, None

        # Decode signature
        try:
            signature_bytes = base64.b64decode(signature_b64)
        except Exception:
            return False, public_key

        # Hash message
        message_hash = CryptoService.hash_message(message_data)

        # Verify signature
        is_valid = CryptoService.verify_signature(
            public_key.public_key,
            message_hash,
            signature_bytes
        )

        return is_valid, public_key

    @staticmethod
    async def register_public_key(
        session: AsyncSession,
        user_id: int,
        public_key_b64: str
    ) -> UserPublicKey:
        """
        Register a new public key for a user.
        
        Args:
            session: Database session
            user_id: ID of the user
            public_key_b64: Base64-encoded Ed25519 public key (32 bytes)
            
        Returns:
            Created UserPublicKey
            
        Raises:
            HTTPException: If public key is invalid or already exists
        """
        # Decode and validate public key
        try:
            public_key_bytes = base64.b64decode(public_key_b64)
            if len(public_key_bytes) != 32:
                raise ValueError("Public key must be 32 bytes")
            # Validate it's a valid Ed25519 public key
            ed25519.Ed25519PublicKey.from_public_bytes(public_key_bytes)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid Ed25519 public key: {str(e)}"
            )

        # Check if key already exists
        stmt = select(UserPublicKey).where(UserPublicKey.public_key == public_key_bytes)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Public key already registered"
            )

        # Deactivate old keys for this user
        stmt = (
            select(UserPublicKey)
            .where(
                UserPublicKey.user_id == user_id,
                UserPublicKey.is_active == True
            )
        )
        result = await session.execute(stmt)
        old_keys = result.scalars().all()
        for old_key in old_keys:
            old_key.is_active = False

        # Create new public key
        new_key = UserPublicKey(
            user_id=user_id,
            public_key=public_key_bytes,
            key_type="ed25519",
            is_active=True
        )
        session.add(new_key)
        await session.flush()
        await session.refresh(new_key)

        return new_key


crypto_service = CryptoService()
