// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * @title AgentRegistry
 * @notice ERC-8004-style on-chain identity registry for autonomous trading agents.
 * @dev Stores agent identity, status, and reputation attestations on Base Sepolia.
 *
 * Each agent is identified by a deterministic bytes32 agentId derived from its
 * wallet address (SHA-256 of "trade_tribunal_v1:{address}").
 *
 * Access control:
 *   - Owner (deployer) can register agents and update any agent's status
 *   - An agent's own wallet can update its own status
 *   - Only owner can attest reputation (the orchestrator wallet)
 */
contract AgentRegistry is Ownable {
    // ── Types ────────────────────────────────────────────────────────────

    enum AgentStatus {
        Pending,   // 0
        Active,    // 1
        Suspended  // 2
    }

    struct AgentData {
        string name;
        address walletAddress;
        string metadataUri;
        AgentStatus status;
        uint256 registeredAt;
        bool exists;
    }

    struct Attestation {
        bytes32 evidenceHash;
        uint256 score;
        uint256 timestamp;
        bool exists;
    }

    // ── Storage ──────────────────────────────────────────────────────────

    mapping(bytes32 => AgentData) private _agents;
    mapping(bytes32 => Attestation) private _attestations;
    bytes32[] private _agentIds;

    // ── Events ───────────────────────────────────────────────────────────

    event AgentRegistered(
        bytes32 indexed agentId,
        string name,
        address walletAddress,
        string metadataUri
    );

    event StatusUpdated(
        bytes32 indexed agentId,
        AgentStatus oldStatus,
        AgentStatus newStatus
    );

    event ReputationAttested(
        bytes32 indexed agentId,
        bytes32 evidenceHash,
        uint256 score,
        uint256 timestamp
    );

    // ── Errors ───────────────────────────────────────────────────────────

    error AgentAlreadyRegistered(bytes32 agentId);
    error AgentNotFound(bytes32 agentId);
    error NotAuthorized(bytes32 agentId, address caller);

    // ── Constructor ──────────────────────────────────────────────────────

    constructor() Ownable(msg.sender) {}

    // ── Write Functions ──────────────────────────────────────────────────

    /**
     * @notice Register a new agent identity.
     * @param agentId Deterministic identifier (SHA-256 hash truncated to bytes32)
     * @param name Human-readable agent name
     * @param walletAddress The agent's Ethereum address (for self-updates)
     * @param metadataUri URI pointing to agent metadata JSON
     */
    function registerAgent(
        bytes32 agentId,
        string calldata name,
        address walletAddress,
        string calldata metadataUri
    ) external onlyOwner {
        if (_agents[agentId].exists) {
            revert AgentAlreadyRegistered(agentId);
        }

        _agents[agentId] = AgentData({
            name: name,
            walletAddress: walletAddress,
            metadataUri: metadataUri,
            status: AgentStatus.Active,
            registeredAt: block.timestamp,
            exists: true
        });
        _agentIds.push(agentId);

        emit AgentRegistered(agentId, name, walletAddress, metadataUri);
    }

    /**
     * @notice Update an agent's status.
     * @dev Callable by the contract owner OR the agent's own wallet address.
     * @param agentId The agent to update
     * @param newStatus The new status to set
     */
    function updateStatus(bytes32 agentId, AgentStatus newStatus) external {
        AgentData storage agent = _agents[agentId];
        if (!agent.exists) {
            revert AgentNotFound(agentId);
        }
        if (msg.sender != owner() && msg.sender != agent.walletAddress) {
            revert NotAuthorized(agentId, msg.sender);
        }

        AgentStatus oldStatus = agent.status;
        agent.status = newStatus;

        emit StatusUpdated(agentId, oldStatus, newStatus);
    }

    /**
     * @notice Record a reputation attestation for an agent.
     * @dev Only callable by the contract owner (orchestrator).
     * @param agentId The agent to attest
     * @param evidenceHash SHA-256 hash of the validation evidence
     * @param score Reputation score (0–100, scaled by 100 for precision → 0–10000)
     */
    function attestReputation(
        bytes32 agentId,
        bytes32 evidenceHash,
        uint256 score
    ) external onlyOwner {
        if (!_agents[agentId].exists) {
            revert AgentNotFound(agentId);
        }

        _attestations[agentId] = Attestation({
            evidenceHash: evidenceHash,
            score: score,
            timestamp: block.timestamp,
            exists: true
        });

        emit ReputationAttested(agentId, evidenceHash, score, block.timestamp);
    }

    // ── View Functions ───────────────────────────────────────────────────

    /**
     * @notice Get agent data by ID.
     * @param agentId The agent to look up
     * @return Agent data struct
     */
    function getAgent(bytes32 agentId) external view returns (AgentData memory) {
        if (!_agents[agentId].exists) {
            revert AgentNotFound(agentId);
        }
        return _agents[agentId];
    }

    /**
     * @notice Check if an agent is registered.
     * @param agentId The agent to check
     * @return True if the agent exists
     */
    function agentExists(bytes32 agentId) external view returns (bool) {
        return _agents[agentId].exists;
    }

    /**
     * @notice Get the latest reputation attestation for an agent.
     * @param agentId The agent to look up
     * @return evidenceHash The evidence hash
     * @return score The reputation score
     * @return timestamp The attestation timestamp
     */
    function getAttestation(bytes32 agentId)
        external
        view
        returns (bytes32 evidenceHash, uint256 score, uint256 timestamp)
    {
        Attestation memory att = _attestations[agentId];
        return (att.evidenceHash, att.score, att.timestamp);
    }

    /**
     * @notice Get the total number of registered agents.
     * @return The count
     */
    function agentCount() external view returns (uint256) {
        return _agentIds.length;
    }

    /**
     * @notice Get an agent ID by index.
     * @param index The index in the registration order
     * @return The agent ID
     */
    function agentIdAt(uint256 index) external view returns (bytes32) {
        return _agentIds[index];
    }
}
