"""Sidebar component helpers."""
from dataclasses import dataclass
from typing import List


@dataclass
class ServerItem:
    id: int
    name: str


def render_sidebar(servers: List[ServerItem]) -> str:
    items = "".join(f"<div class='server'>{server.name[0].upper()}</div>" for server in servers)
    return f"<nav class='sidebar'>{items}</nav>"
