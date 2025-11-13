"""Channel list renderer."""
from dataclasses import dataclass
from typing import Iterable


@dataclass
class ChannelView:
    id: int
    name: str
    type: str


def render_channels(channels: Iterable[ChannelView]) -> str:
    return "".join(
        f"<div class='channel-item channel-{channel.type}' data-id='{channel.id}'>#{channel.name}</div>"
        for channel in channels
    )
