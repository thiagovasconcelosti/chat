"""Async WebSocket client helper for PyWebview."""
from __future__ import annotations

import asyncio
from typing import Optional, Protocol

import websockets


class MessageHandler(Protocol):
    async def __call__(self, message: str) -> None: ...


class WebSocketClient:
    def __init__(self, url: str, token: str, on_message: MessageHandler) -> None:
        self._url = f"{url}?token={token}"
        self._on_message = on_message
        self._connection: Optional[websockets.WebSocketClientProtocol] = None
        self._task: Optional[asyncio.Task[None]] = None

    async def connect(self) -> None:
        self._connection = await websockets.connect(self._url)
        self._task = asyncio.create_task(self._listen())

    async def _listen(self) -> None:
        assert self._connection is not None
        async for message in self._connection:
            await self._on_message(message)

    async def send(self, payload: str) -> None:
        if not self._connection:
            raise RuntimeError("WebSocket not connected")
        await self._connection.send(payload)

    async def close(self) -> None:
        if self._connection:
            await self._connection.close()
        if self._task:
            await self._task
