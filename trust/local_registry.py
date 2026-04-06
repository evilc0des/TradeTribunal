from __future__ import annotations

import hashlib
import json
import uuid

from logging_config import get_logger
from storage.database import get_session_factory
from storage.models import AgentIdentityRecord
from storage.repository import get_all_identities, get_identity_by_agent_id, save_identity
from trust.identity import AgentIdentity

log = get_logger("local_registry")

VALID_STATUSES = {"pending", "active", "suspended"}


class LocalIdentityRegistry:
    """SQLite-backed identity registry implementing IdentityRegistry protocol."""

    async def register(self, identity: AgentIdentity) -> str:
        factory = get_session_factory()
        async with factory() as session:
            async with session.begin():
                existing = await get_identity_by_agent_id(session, identity.agent_id)
                if existing:
                    log.info("identity_already_registered", agent_id=identity.agent_id)
                    return existing.id

                record = AgentIdentityRecord(
                    id=f"ident-{uuid.uuid4().hex[:12]}",
                    agent_id=identity.agent_id,
                    name=identity.name,
                    description=identity.description,
                    wallet_address=identity.wallet_address,
                    capabilities=json.dumps(identity.capabilities),
                    status=identity.status,
                    metadata_uri=identity.metadata_uri,
                    timestamp=identity.registered_at,
                )
                record_id = await save_identity(session, record)
                log.info("identity_registered", agent_id=identity.agent_id, record_id=record_id)
                return record_id

    async def get(self, agent_id: str) -> AgentIdentity | None:
        factory = get_session_factory()
        async with factory() as session:
            record = await get_identity_by_agent_id(session, agent_id)
            if not record:
                return None
            return AgentIdentity(
                agent_id=record.agent_id,
                name=record.name,
                description=record.description,
                capabilities=json.loads(record.capabilities),
                wallet_address=record.wallet_address,
                status=record.status,
                metadata_uri=record.metadata_uri,
                registered_at=record.timestamp,
            )

    async def update_status(self, agent_id: str, status: str) -> bool:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {status}. Must be one of {VALID_STATUSES}")

        factory = get_session_factory()
        async with factory() as session:
            async with session.begin():
                record = await get_identity_by_agent_id(session, agent_id)
                if not record:
                    return False
                record.status = status
                await session.flush()
                log.info("identity_status_updated", agent_id=agent_id, status=status)
                return True

    async def get_all(self) -> list[AgentIdentity]:
        factory = get_session_factory()
        async with factory() as session:
            records = await get_all_identities(session)
            return [
                AgentIdentity(
                    agent_id=r.agent_id,
                    name=r.name,
                    description=r.description,
                    capabilities=json.loads(r.capabilities),
                    wallet_address=r.wallet_address,
                    status=r.status,
                    metadata_uri=r.metadata_uri,
                    registered_at=r.timestamp,
                )
                for r in records
            ]


def generate_agent_id(wallet_address: str) -> str:
    """Generate deterministic agent_id from wallet address."""
    return hashlib.sha256(f"trade_tribunal_v1:{wallet_address}".encode()).hexdigest()[:24]
