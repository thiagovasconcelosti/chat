"""Simple in-memory notification dispatcher."""
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, List, Protocol


class NotificationHandler(Protocol):
    async def __call__(self, event: str, payload: dict) -> None: ...


class NotificationBus:
    def __init__(self) -> None:
        self._listeners: Dict[str, List[NotificationHandler]] = defaultdict(list)
        self._queue: Deque[tuple[str, dict]] = deque()

    def subscribe(self, event: str, handler: NotificationHandler) -> None:
        self._listeners[event].append(handler)

    def publish(self, event: str, payload: dict) -> None:
        self._queue.append((event, payload))

    async def drain(self) -> None:
        while self._queue:
            event, payload = self._queue.popleft()
            for handler in self._listeners[event]:
                await handler(event, payload)


notification_bus = NotificationBus()
