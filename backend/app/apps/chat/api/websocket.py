"""WebSocket endpoints for real-time events (presence, typing, notifications)."""
import asyncio
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Deque, Dict, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from fastapi.exceptions import WebSocketException

from ....core.config import get_settings
from ....core.database import async_session_factory
from ...auth.models import User
from ...auth.services import decode_token
from ...guilds import repository as guild_repository
from ...guilds import services as guild_services
from ...presence.services import PresenceState, presence_registry
from ..services import fetch_recent_messages
from ..schemas import MessageRead

router = APIRouter(tags=["chat-stream"], prefix="/ws")
settings = get_settings()

# Rate limiting para typing indicators
TYPING_RATE_LIMIT = 3  # Max 3 typing events
TYPING_WINDOW_SECONDS = 5  # Em 5 segundos


@dataclass
class ConnectionInfo:
    user_id: int
    username: str
    guild_id: int
    ping_task: Optional[asyncio.Task] = None


_connections: Dict[int, Dict[WebSocket, ConnectionInfo]] = defaultdict(dict)
_typing_rate: Dict[tuple[int, int], Deque[datetime]] = defaultdict(deque)


def _serialize_presence(state: PresenceState) -> dict:
    return {
        "user_id": state.user_id,
        "status": state.status,
        "last_seen": state.last_seen.isoformat(),
    }


async def _safe_send(websocket: WebSocket, payload: dict) -> None:
    try:
        await websocket.send_json(payload)
    except (RuntimeError, WebSocketDisconnect):
        pass


async def _broadcast_to_channel(channel_id: int, payload: dict) -> None:
    """Broadcast event para todos conectados no canal."""
    for websocket in list(_connections[channel_id].keys()):
        await _safe_send(websocket, payload)


async def _broadcast_to_guild(guild_id: int, payload: dict) -> None:
    """Broadcast event para todos conectados na guild."""
    for channel_connections in list(_connections.values()):
        for websocket, info in list(channel_connections.items()):
            if info.guild_id == guild_id:
                await _safe_send(websocket, payload)


async def broadcast_message_edited(channel_id: int, message_data: dict) -> None:
    """Função pública para broadcast de mensagem editada."""
    payload = {
        "type": "message.edited",
        "payload": message_data
    }
    await _broadcast_to_channel(channel_id, payload)


def _allow_typing(user_id: int, channel_id: int) -> bool:
    window = _typing_rate[(channel_id, user_id)]
    now = datetime.now(timezone.utc)
    while window and (now - window[0]).total_seconds() > TYPING_WINDOW_SECONDS:
        window.popleft()

    if len(window) >= TYPING_RATE_LIMIT:
        return False

    window.append(now)
    return True


async def _send_presence_snapshot(websocket: WebSocket, guild_id: int) -> None:
    snapshot = [_serialize_presence(state) for state in presence_registry.list_active(guild_id)]
    await _safe_send(websocket, {"type": "presence.snapshot", "payload": snapshot})


async def _broadcast_presence(guild_id: int, state: PresenceState) -> None:
    payload = {"type": "presence.update", "payload": _serialize_presence(state)}
    await _broadcast_to_guild(guild_id, payload)


async def _send_history(websocket: WebSocket, user: User, channel_id: int) -> None:
    """Envia histórico de mensagens ao conectar (apenas para referência)."""
    async with async_session_factory() as session:
        messages = await fetch_recent_messages(session, user, channel_id)
    payload = [
        MessageRead.model_validate(message).model_dump(mode="json")
        for message in messages
    ]
    await _safe_send(websocket, {"type": "history", "payload": payload})


async def _server_ping_loop(websocket: WebSocket) -> None:
    """
    Envia pings periódicos do servidor para manter a conexão viva.
    Isso previne que proxies/load balancers fechem conexões inativas.
    """
    try:
        while True:
            await asyncio.sleep(settings.websocket_ping_interval)
            await _safe_send(websocket, {"type": "server_ping"})
    except (asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
        pass


async def _resolve_identity(user_id: int, channel_id: int) -> tuple[User, int]:
    async with async_session_factory() as session:
        user = await session.get(User, user_id)
        if not user:
            raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid user")

        channel = await guild_services.get_channel(session, channel_id)
        membership = await guild_repository.get_membership(session, channel.guild_id, user.id)
        if not membership:
            raise WebSocketException(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="User not a member of channel guild",
            )

        return user, channel.guild_id


def _cleanup_rate_limit(channel_id: int, user_id: int) -> None:
    channel_connections = _connections.get(channel_id, {})
    if any(info.user_id == user_id for info in channel_connections.values()):
        return
    _typing_rate.pop((channel_id, user_id), None)


@router.websocket("/channels/{channel_id}")
async def channel_socket(websocket: WebSocket, channel_id: int) -> None:
    """
    WebSocket para eventos em tempo real (presence, typing, notificações).
    
    IMPORTANTE: Mensagens de chat NÃO passam mais por aqui.
    Mensagens vão via Ion SFU Data Channels.
    
    Este WebSocket é apenas para:
    - Presence updates (online/offline/idle)
    - Typing indicators
    - Notificações de edição/exclusão de mensagens
    - Eventos de sistema
    - Ping/Pong para manter conexão viva
    """
    token = websocket.query_params.get("token")
    if not token:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Missing auth token")

    payload = decode_token(token)
    user, guild_id = await _resolve_identity(int(payload.sub), channel_id)

    await websocket.accept()

    connection = ConnectionInfo(user_id=user.id, username=user.username, guild_id=guild_id)
    _connections[channel_id][websocket] = connection

    # Iniciar loop de ping do servidor
    ping_task = asyncio.create_task(_server_ping_loop(websocket))
    connection.ping_task = ping_task

    # Enviar snapshot de presence
    state, is_first_connection = presence_registry.set_status(guild_id, user, status="online")
    await _send_presence_snapshot(websocket, guild_id)
    if is_first_connection:
        await _broadcast_presence(guild_id, state)
    
    # Enviar histórico (apenas para referência inicial)
    await _send_history(websocket, user, channel_id)

    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")
            
            # PING/PONG para manter conexão viva
            if event_type == "ping":
                await _safe_send(websocket, {"type": "pong"})
                continue
            
            # TYPING INDICATOR
            if event_type == "typing.start":
                if _allow_typing(user.id, channel_id):
                    await _broadcast_to_channel(
                        channel_id,
                        {
                            "type": "typing.start",
                            "payload": {
                                "user_id": user.id,
                                "username": user.username,
                                "channel_id": channel_id
                            }
                        }
                    )
            
            elif event_type == "typing.stop":
                await _broadcast_to_channel(
                    channel_id,
                    {
                        "type": "typing.stop",
                        "payload": {
                            "user_id": user.id,
                            "channel_id": channel_id
                        }
                    }
                )
            
            # PRESENCE UPDATE
            elif event_type == "presence.update":
                new_status = data.get("status", "online")
                if new_status in ("online", "idle", "dnd", "offline"):
                    state, _ = presence_registry.set_status(guild_id, user, status=new_status)
                    await _broadcast_presence(guild_id, state)
            
            # MESSAGE EDITED (broadcast para o canal)
            elif event_type == "message.edited":
                message_data = data.get("payload", {})
                await _broadcast_to_channel(
                    channel_id,
                    {
                        "type": "message.edited",
                        "payload": message_data
                    }
                )
            
            # MENSAGENS: Ignoradas (vão via Ion SFU Data Channel)
            elif event_type == "message":
                await _safe_send(
                    websocket,
                    {
                        "type": "error",
                        "payload": {
                            "message": "Messages should be sent via Ion SFU Data Channel, not WebSocket"
                        }
                    }
                )
    
    except WebSocketDisconnect:
        pass
    finally:
        # Cancelar task de ping
        if connection.ping_task:
            connection.ping_task.cancel()
            try:
                await connection.ping_task
            except asyncio.CancelledError:
                pass
        
        _connections[channel_id].pop(websocket, None)
        if not _connections[channel_id]:
            _connections.pop(channel_id, None)
        presence_state = presence_registry.remove(guild_id, user.id)
        if presence_state:
            await _broadcast_presence(guild_id, presence_state)
        _cleanup_rate_limit(channel_id, user.id)
