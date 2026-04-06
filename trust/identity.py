from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol, runtime_checkable


@dataclass
class AgentIdentity:
    agent_id: str
    name: str
    description: str = ""
    capabilities: list[str] = field(default_factory=list)
    wallet_address: str = ""
    status: str = "pending"  # pending, active, suspended
    metadata_uri: str = ""
    registered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@runtime_checkable
class IdentityRegistry(Protocol):
    """Protocol for agent identity registration and lookup."""

    async def register(self, identity: AgentIdentity) -> str: ...
    async def get(self, agent_id: str) -> AgentIdentity | None: ...
    async def update_status(self, agent_id: str, status: str) -> bool: ...
    async def get_all(self) -> list[AgentIdentity]: ...
