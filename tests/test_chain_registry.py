"""Tests for chain_utils and chain_registry with mocked Web3."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from trust.chain_registry import ChainIdentityRegistry, _agent_id_to_bytes32, STATUS_MAP, STATUS_REVERSE
from trust.identity import AgentIdentity


# ── Helpers ───────────────────────────────────────────────────────────────

FAKE_AGENT_ID = "aabbccdd" * 3  # 24 hex chars
FAKE_WALLET = "0x" + "ab" * 20
FAKE_TX_HASH = b"\x01" * 32


def _make_identity(agent_id: str = FAKE_AGENT_ID) -> AgentIdentity:
    return AgentIdentity(
        agent_id=agent_id,
        name="Prosecutor",
        description="Test agent",
        wallet_address=FAKE_WALLET,
        status="active",
        metadata_uri="ipfs://test",
    )


def _mock_receipt():
    return {"transactionHash": FAKE_TX_HASH, "status": 1}


# ── Unit tests ────────────────────────────────────────────────────────────


class TestAgentIdConversion:
    def test_to_bytes32_pads(self):
        result = _agent_id_to_bytes32("aabb")
        assert len(result) == 32
        assert result[:2] == b"\xaa\xbb"
        assert result[2:] == b"\x00" * 30

    def test_to_bytes32_full(self):
        hex_str = "aa" * 32
        result = _agent_id_to_bytes32(hex_str)
        assert len(result) == 32
        assert result == bytes.fromhex(hex_str)


class TestStatusMaps:
    def test_forward(self):
        assert STATUS_MAP["pending"] == 0
        assert STATUS_MAP["active"] == 1
        assert STATUS_MAP["suspended"] == 2

    def test_reverse(self):
        assert STATUS_REVERSE[0] == "pending"
        assert STATUS_REVERSE[1] == "active"
        assert STATUS_REVERSE[2] == "suspended"


class TestChainRegistryRegister:
    @pytest.fixture
    def mock_w3(self):
        w3 = MagicMock()
        w3.eth = MagicMock()
        return w3

    @pytest.fixture
    def mock_contract(self):
        return MagicMock()

    @pytest.fixture
    def registry(self, mock_w3, mock_contract):
        with patch("trust.chain_registry.get_web3", return_value=mock_w3), \
             patch("trust.chain_registry.get_registry_contract", return_value=mock_contract):
            return ChainIdentityRegistry(w3=mock_w3)

    @pytest.mark.asyncio
    async def test_register(self, registry, mock_contract):
        identity = _make_identity()
        fn_mock = MagicMock()
        mock_contract.functions.registerAgent.return_value = fn_mock

        with patch("trust.chain_registry.send_tx", new_callable=AsyncMock, return_value=_mock_receipt()), \
             patch("trust.chain_registry.get_settings") as mock_settings:
            mock_settings.return_value.deployer_private_key = "0x" + "ab" * 32
            result = await registry.register(identity)

        assert result == FAKE_AGENT_ID
        mock_contract.functions.registerAgent.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_found(self, registry, mock_contract):
        mock_contract.functions.agentExists.return_value.call = AsyncMock(return_value=True)
        mock_contract.functions.getAgent.return_value.call = AsyncMock(
            return_value=("Prosecutor", FAKE_WALLET, "ipfs://test", 1, 1700000000, True)
        )

        agent = await registry.get(FAKE_AGENT_ID)
        assert agent is not None
        assert agent.name == "Prosecutor"
        assert agent.status == "active"
        assert agent.wallet_address == FAKE_WALLET

    @pytest.mark.asyncio
    async def test_get_not_found(self, registry, mock_contract):
        mock_contract.functions.agentExists.return_value.call = AsyncMock(return_value=False)
        assert await registry.get(FAKE_AGENT_ID) is None

    @pytest.mark.asyncio
    async def test_update_status(self, registry, mock_contract):
        fn_mock = MagicMock()
        mock_contract.functions.updateStatus.return_value = fn_mock

        with patch("trust.chain_registry.send_tx", new_callable=AsyncMock, return_value=_mock_receipt()), \
             patch("trust.chain_registry.get_settings") as mock_settings:
            mock_settings.return_value.deployer_private_key = "0x" + "ab" * 32
            result = await registry.update_status(FAKE_AGENT_ID, "suspended")

        assert result is True
        mock_contract.functions.updateStatus.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_all(self, registry, mock_contract):
        mock_contract.functions.agentCount.return_value.call = AsyncMock(return_value=1)
        mock_contract.functions.agentIdAt.return_value.call = AsyncMock(
            return_value=_agent_id_to_bytes32(FAKE_AGENT_ID)
        )
        mock_contract.functions.getAgent.return_value.call = AsyncMock(
            return_value=("Judge", FAKE_WALLET, "", 1, 1700000000, True)
        )

        agents = await registry.get_all()
        assert len(agents) == 1
        assert agents[0].name == "Judge"

    @pytest.mark.asyncio
    async def test_attest_reputation(self, registry, mock_contract):
        fn_mock = MagicMock()
        mock_contract.functions.attestReputation.return_value = fn_mock
        evidence = "aa" * 32

        with patch("trust.chain_registry.send_tx", new_callable=AsyncMock, return_value=_mock_receipt()), \
             patch("trust.chain_registry.get_settings") as mock_settings:
            mock_settings.return_value.deployer_private_key = "0x" + "ab" * 32
            tx_hash = await registry.attest_reputation(FAKE_AGENT_ID, evidence, 8500)

        assert tx_hash == FAKE_TX_HASH.hex()

    @pytest.mark.asyncio
    async def test_get_attestation_empty(self, registry, mock_contract):
        mock_contract.functions.getAttestation.return_value.call = AsyncMock(
            return_value=(b"\x00" * 32, 0, 0)
        )
        result = await registry.get_attestation(FAKE_AGENT_ID)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_attestation_exists(self, registry, mock_contract):
        ev = b"\xaa" * 32
        mock_contract.functions.getAttestation.return_value.call = AsyncMock(
            return_value=(ev, 8500, 1700000000)
        )
        result = await registry.get_attestation(FAKE_AGENT_ID)
        assert result is not None
        assert result["score"] == 8500
        assert "2023-11-14" in result["timestamp"]


class TestChainUtils:
    def test_load_abi(self):
        from trust.chain_utils import _ABI_PATH

        assert _ABI_PATH.exists(), f"ABI file not found at {_ABI_PATH}"
        with open(_ABI_PATH) as f:
            abi = json.load(f)
        assert isinstance(abi, list)
        func_names = {item["name"] for item in abi if item.get("type") == "function"}
        assert "registerAgent" in func_names
        assert "getAgent" in func_names
        assert "attestReputation" in func_names

    @patch("trust.chain_utils.get_settings")
    def test_get_web3(self, mock_settings):
        mock_settings.return_value.base_sepolia_rpc_url = "https://sepolia.base.org"
        from trust.chain_utils import get_web3

        w3 = get_web3()
        assert w3 is not None

    @patch("trust.chain_utils.get_settings")
    def test_get_registry_contract_no_address(self, mock_settings):
        mock_settings.return_value.agent_registry_address = ""
        from trust.chain_utils import get_registry_contract

        with pytest.raises(ValueError, match="AGENT_REGISTRY_ADDRESS not set"):
            get_registry_contract()
