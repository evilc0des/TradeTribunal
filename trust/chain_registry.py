from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from web3 import AsyncWeb3

from config import get_settings
from logging_config import get_logger
from trust.chain_utils import get_registry_contract, get_web3, send_tx
from trust.identity import AgentIdentity

log = get_logger("chain_registry")

STATUS_MAP = {"pending": 0, "active": 1, "suspended": 2}
STATUS_REVERSE = {v: k for k, v in STATUS_MAP.items()}


def _agent_id_to_bytes32(agent_id: str) -> bytes:
    """Convert a hex agent_id string to a left-padded bytes32."""
    raw = bytes.fromhex(agent_id)
    return raw.ljust(32, b"\x00")


class ChainIdentityRegistry:
    """On-chain identity registry backed by AgentRegistry.sol on Base Sepolia."""

    def __init__(self, w3: AsyncWeb3 | None = None) -> None:
        self._w3 = w3 or get_web3()
        self._contract = get_registry_contract(self._w3)

    async def register(self, identity: AgentIdentity) -> str:
        settings = get_settings()
        agent_bytes = _agent_id_to_bytes32(identity.agent_id)
        wallet = AsyncWeb3.to_checksum_address(identity.wallet_address)

        fn = self._contract.functions.registerAgent(
            agent_bytes,
            identity.name,
            wallet,
            identity.metadata_uri,
        )
        receipt = await send_tx(self._w3, fn, private_key=settings.deployer_private_key)
        log.info(
            "agent_registered_on_chain",
            agent_id=identity.agent_id,
            tx=receipt["transactionHash"].hex(),
        )
        return identity.agent_id

    async def get(self, agent_id: str) -> AgentIdentity | None:
        agent_bytes = _agent_id_to_bytes32(agent_id)

        exists = await self._contract.functions.agentExists(agent_bytes).call()
        if not exists:
            return None

        data = await self._contract.functions.getAgent(agent_bytes).call()
        # data = (name, walletAddress, metadataUri, status, registeredAt, exists)
        return AgentIdentity(
            agent_id=agent_id,
            name=data[0],
            wallet_address=data[1],
            metadata_uri=data[2],
            status=STATUS_REVERSE.get(data[3], "pending"),
            registered_at=datetime.fromtimestamp(data[4], tz=timezone.utc),
        )

    async def update_status(self, agent_id: str, status: str) -> bool:
        settings = get_settings()
        agent_bytes = _agent_id_to_bytes32(agent_id)
        status_int = STATUS_MAP.get(status, 0)

        fn = self._contract.functions.updateStatus(agent_bytes, status_int)
        receipt = await send_tx(self._w3, fn, private_key=settings.deployer_private_key)
        log.info(
            "status_updated_on_chain",
            agent_id=agent_id,
            status=status,
            tx=receipt["transactionHash"].hex(),
        )
        return receipt["status"] == 1

    async def get_all(self) -> list[AgentIdentity]:
        count = await self._contract.functions.agentCount().call()
        agents: list[AgentIdentity] = []
        for i in range(count):
            aid_bytes = await self._contract.functions.agentIdAt(i).call()
            data = await self._contract.functions.getAgent(aid_bytes).call()
            agents.append(
                AgentIdentity(
                    agent_id=aid_bytes.hex().rstrip("0") or "0",
                    name=data[0],
                    wallet_address=data[1],
                    metadata_uri=data[2],
                    status=STATUS_REVERSE.get(data[3], "pending"),
                    registered_at=datetime.fromtimestamp(data[4], tz=timezone.utc),
                )
            )
        return agents

    async def attest_reputation(
        self, agent_id: str, evidence_hash: str, score: int
    ) -> str:
        """Record a reputation attestation on-chain.

        Args:
            agent_id: Hex agent identifier
            evidence_hash: SHA-256 hex digest of the evidence payload
            score: Reputation score scaled by 100 (e.g. 85.00 → 8500)

        Returns:
            Transaction hash hex string
        """
        settings = get_settings()
        agent_bytes = _agent_id_to_bytes32(agent_id)
        ev_bytes = bytes.fromhex(evidence_hash).ljust(32, b"\x00")

        fn = self._contract.functions.attestReputation(agent_bytes, ev_bytes, score)
        receipt = await send_tx(self._w3, fn, private_key=settings.deployer_private_key)
        tx_hash = receipt["transactionHash"].hex()
        log.info(
            "reputation_attested_on_chain",
            agent_id=agent_id,
            score=score,
            tx=tx_hash,
        )
        return tx_hash

    async def get_attestation(self, agent_id: str) -> dict | None:
        agent_bytes = _agent_id_to_bytes32(agent_id)
        ev_hash, score, ts = await self._contract.functions.getAttestation(
            agent_bytes
        ).call()
        if ts == 0:
            return None
        return {
            "evidence_hash": ev_hash.hex(),
            "score": score,
            "timestamp": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
        }
