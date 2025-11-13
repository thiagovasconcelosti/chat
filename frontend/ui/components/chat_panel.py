"""Chat panel component renderer."""
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass
class ChatMessage:
    author: str
    content: str
    created_at: datetime


def render_chat(messages: Iterable[ChatMessage]) -> str:
    rows = []
    for message in messages:
        timestamp = message.created_at.strftime("%H:%M")
        rows.append(
            f"<div class='chat-message'><span class='author'>{message.author}</span>"
            f"<span class='timestamp'>{timestamp}</span>"
            f"<div class='content'>{message.content}</div></div>"
        )
    return "".join(rows)
