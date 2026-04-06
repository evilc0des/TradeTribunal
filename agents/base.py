from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class AgentOutput(BaseModel):
    agent_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class AgentProtocol(Protocol):
    name: str

    async def run(self, context: dict[str, Any]) -> AgentOutput: ...
