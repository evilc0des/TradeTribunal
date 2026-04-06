"""Tests for ERC-8004 identity stub and local registry."""
from __future__ import annotations

import pytest

from storage.database import init_db
from trust.identity import AgentIdentity
from trust.local_registry import LocalIdentityRegistry, generate_agent_id


@pytest.fixture(autouse=True)
async def setup_db():
    await init_db()


@pytest.fixture
def registry():
    return LocalIdentityRegistry()


@pytest.fixture
def sample_identity():
    return AgentIdentity(
        agent_id="test-agent-001",
        name="Test Agent",
        description="A test trading agent",
        capabilities=["research", "tribunal"],
        wallet_address="0x1234567890abcdef1234567890abcdef12345678",
        status="active",
    )


class TestLocalIdentityRegistry:
    async def test_register(self, registry, sample_identity):
        record_id = await registry.register(sample_identity)
        assert record_id.startswith("ident-")

    async def test_register_idempotent(self, registry, sample_identity):
        id1 = await registry.register(sample_identity)
        id2 = await registry.register(sample_identity)
        assert id1 == id2  # Same identity, same record

    async def test_get(self, registry, sample_identity):
        await registry.register(sample_identity)
        retrieved = await registry.get("test-agent-001")
        assert retrieved is not None
        assert retrieved.name == "Test Agent"
        assert retrieved.capabilities == ["research", "tribunal"]

    async def test_get_not_found(self, registry):
        result = await registry.get("nonexistent")
        assert result is None

    async def test_update_status(self, registry, sample_identity):
        await registry.register(sample_identity)
        result = await registry.update_status("test-agent-001", "suspended")
        assert result is True
        updated = await registry.get("test-agent-001")
        assert updated.status == "suspended"

    async def test_update_status_invalid(self, registry, sample_identity):
        await registry.register(sample_identity)
        with pytest.raises(ValueError, match="Invalid status"):
            await registry.update_status("test-agent-001", "invalid_status")

    async def test_update_status_not_found(self, registry):
        result = await registry.update_status("nonexistent", "active")
        assert result is False

    async def test_get_all(self, registry, sample_identity):
        await registry.register(sample_identity)
        identity2 = AgentIdentity(
            agent_id="test-agent-002",
            name="Test Agent 2",
            wallet_address="0xabcdef",
            status="pending",
        )
        await registry.register(identity2)
        all_identities = await registry.get_all()
        assert len(all_identities) >= 2


class TestGenerateAgentId:
    def test_deterministic(self):
        addr = "0x1234567890abcdef"
        id1 = generate_agent_id(addr)
        id2 = generate_agent_id(addr)
        assert id1 == id2

    def test_different_addresses_different_ids(self):
        id1 = generate_agent_id("0xaaa")
        id2 = generate_agent_id("0xbbb")
        assert id1 != id2

    def test_length(self):
        agent_id = generate_agent_id("0x123")
        assert len(agent_id) == 24
