"""Presence indicator component."""
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass
class PresenceView:
    user_id: int
    username: str
    status: str
    last_seen: datetime


def render_presence(presence: Iterable[PresenceView]) -> str:
    rows = []
    for entry in presence:
        last_seen = entry.last_seen.strftime("%H:%M")
        rows.append(
            f"<div class='presence {entry.status}'>"
            f"<span class='user'>{entry.username}</span>"
            f"<span class='last-seen'>{last_seen}</span>"
            "</div>"
        )
    return "".join(rows)
