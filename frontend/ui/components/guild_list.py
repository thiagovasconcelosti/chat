"""Guild list renderer."""
from dataclasses import dataclass
from typing import Iterable


@dataclass
class GuildView:
    id: int
    name: str


def render_guilds(guilds: Iterable[GuildView]) -> str:
    return "".join(f"<div class='guild-item' data-id='{guild.id}'>{guild.name}</div>" for guild in guilds)
