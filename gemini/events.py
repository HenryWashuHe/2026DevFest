"""Event system for streaming agent progress to the frontend."""

import asyncio
import json
import time
from dataclasses import dataclass, field


@dataclass
class AgentEvent:
    """A single event from the diagnostic pipeline."""

    agent: str
    status: str  # "started" | "thinking" | "completed" | "error"
    message: str
    data: dict | None = None
    timestamp: float = field(default_factory=time.time)

    def to_sse(self) -> str:
        payload = {
            "agent": self.agent,
            "status": self.status,
            "message": self.message,
            "data": self.data,
            "timestamp": self.timestamp,
        }
        return f"data: {json.dumps(payload)}\n\n"


class EventBus:
    """Async event bus for streaming pipeline progress."""

    def __init__(self, maxsize: int = 100):
        self._queue: asyncio.Queue[AgentEvent | None] = asyncio.Queue(maxsize=maxsize)
        self._finished = False
        self.final_result: dict | None = None

    async def emit(self, agent: str, status: str, message: str, data: dict | None = None):
        event = AgentEvent(agent=agent, status=status, message=message, data=data)
        await self._queue.put(event)

    async def finish(self, final_result: dict):
        self.final_result = final_result
        await self._queue.put(
            AgentEvent(agent="pipeline", status="completed", message="Analysis complete", data=final_result)
        )
        await self._queue.put(None)  # sentinel
        self._finished = True

    async def error(self, message: str):
        await self._queue.put(
            AgentEvent(agent="pipeline", status="error", message=message)
        )
        await self._queue.put(None)
        self._finished = True

    async def stream(self, timeout: float = 300.0, heartbeat_interval: float = 10.0):
        """Yield SSE events until pipeline completes or timeout expires.

        Sends SSE comment heartbeats every heartbeat_interval seconds
        to keep the connection alive during long Gemini calls.
        """
        while True:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=heartbeat_interval)
            except asyncio.TimeoutError:
                # No event yet — send keepalive ping
                yield ": heartbeat\n\n"
                continue
            if event is None:
                break
            yield event.to_sse()
