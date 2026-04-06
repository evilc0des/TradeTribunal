from __future__ import annotations

from trust.identity import AgentIdentity


class ChainIdentityRegistry:
    """ERC-8004 on-chain identity registry stub.

    This registry is intended to interact with an ERC-8004 compatible smart contract
    deployed on an EVM chain (e.g. Base Sepolia, Arbitrum Sepolia) for:

    - Registering agent identity on-chain (name, capabilities, wallet address)
    - Updating agent status (pending → active → suspended)
    - Recording reputation commitments and validation attestations
    - Linking local trade lifecycle events to on-chain identity

    The contract interface would expose:
        - registerAgent(bytes32 agentId, string name, string metadataUri) → uint256 tokenId
        - updateStatus(bytes32 agentId, uint8 status)
        - getAgent(bytes32 agentId) → AgentData
        - attestReputation(bytes32 agentId, bytes32 evidenceHash, uint256 score)

    Chain deployment is deferred. Use LocalIdentityRegistry for local development.
    """

    async def register(self, identity: AgentIdentity) -> str:
        raise NotImplementedError(
            "Chain deployment deferred — use LocalIdentityRegistry for local development. "
            "This will interact with an ERC-8004 contract once a testnet is chosen."
        )

    async def get(self, agent_id: str) -> AgentIdentity | None:
        raise NotImplementedError(
            "Chain deployment deferred — use LocalIdentityRegistry for local development."
        )

    async def update_status(self, agent_id: str, status: str) -> bool:
        raise NotImplementedError(
            "Chain deployment deferred — use LocalIdentityRegistry for local development."
        )

    async def get_all(self) -> list[AgentIdentity]:
        raise NotImplementedError(
            "Chain deployment deferred — use LocalIdentityRegistry for local development."
        )
