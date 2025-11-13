"""In-memory presence tracking utilities."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from ..auth.models import User


@dataclass
class PresenceState:
    user_id: int
    status: str
    last_seen: datetime


class PresenceRegistry:
    def __init__(self) -> None:
        self._guild_presence: Dict[int, Dict[int, PresenceState]] = defaultdict(dict)
        self._connection_counts: Dict[int, Dict[int, int]] = defaultdict(lambda: defaultdict(int))

    def set_status(self, guild_id: int, user: User, status: str) -> tuple[PresenceState, bool]:
        connections = self._connection_counts[guild_id]
        is_new = connections[user.id] == 0
        connections[user.id] += 1

        state = PresenceState(user_id=user.id, status=status, last_seen=datetime.now(timezone.utc))
        self._guild_presence[guild_id][user.id] = state
        return state, is_new

    def remove(self, guild_id: int, user_id: int) -> Optional[PresenceState]:
        user_connections = self._connection_counts[guild_id]
        remaining = user_connections.get(user_id, 0) - 1

        if remaining > 0:
            user_connections[user_id] = remaining
            state = self._guild_presence[guild_id].get(user_id)
            if state:
                state.last_seen = datetime.now(timezone.utc)
            return None

        user_connections.pop(user_id, None)
        state = self._guild_presence[guild_id].pop(user_id, None)
        if state:
            state = PresenceState(user_id=user_id, status="offline", last_seen=datetime.now(timezone.utc))
        return state

    def list_active(self, guild_id: int) -> List[PresenceState]:
        return list(self._guild_presence[guild_id].values())


presence_registry = PresenceRegistry()
