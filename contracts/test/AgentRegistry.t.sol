// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../src/AgentRegistry.sol";

contract AgentRegistryTest is Test {
    AgentRegistry public registry;
    address public owner;
    address public agentWallet;
    address public stranger;
    bytes32 public agentId;

    event AgentRegistered(
        bytes32 indexed agentId,
        string name,
        address walletAddress,
        string metadataUri
    );

    event StatusUpdated(
        bytes32 indexed agentId,
        AgentRegistry.AgentStatus oldStatus,
        AgentRegistry.AgentStatus newStatus
    );

    event ReputationAttested(
        bytes32 indexed agentId,
        bytes32 evidenceHash,
        uint256 score,
        uint256 timestamp
    );

    function setUp() public {
        owner = address(this);
        agentWallet = vm.addr(1);
        stranger = vm.addr(2);
        agentId = keccak256("test_agent_001");

        registry = new AgentRegistry();
    }

    // ── Registration ─────────────────────────────────────────────────────

    function test_registerAgent() public {
        vm.expectEmit(true, false, false, true);
        emit AgentRegistered(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        AgentRegistry.AgentData memory data = registry.getAgent(agentId);
        assertEq(data.name, "Prosecutor");
        assertEq(data.walletAddress, agentWallet);
        assertEq(data.metadataUri, "ipfs://meta");
        assertEq(uint8(data.status), uint8(AgentRegistry.AgentStatus.Active));
        assertTrue(data.exists);
        assertEq(registry.agentCount(), 1);
        assertEq(registry.agentIdAt(0), agentId);
    }

    function test_registerAgent_duplicate_reverts() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        vm.expectRevert(
            abi.encodeWithSelector(AgentRegistry.AgentAlreadyRegistered.selector, agentId)
        );
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");
    }

    function test_registerAgent_onlyOwner() public {
        vm.prank(stranger);
        vm.expectRevert(
            abi.encodeWithSelector(
                bytes4(keccak256("OwnableUnauthorizedAccount(address)")),
                stranger
            )
        );
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");
    }

    // ── Get Agent ────────────────────────────────────────────────────────

    function test_getAgent_notFound_reverts() public {
        vm.expectRevert(
            abi.encodeWithSelector(AgentRegistry.AgentNotFound.selector, agentId)
        );
        registry.getAgent(agentId);
    }

    function test_agentExists() public {
        assertFalse(registry.agentExists(agentId));
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");
        assertTrue(registry.agentExists(agentId));
    }

    // ── Status Update ────────────────────────────────────────────────────

    function test_updateStatus_asOwner() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        vm.expectEmit(true, false, false, true);
        emit StatusUpdated(
            agentId,
            AgentRegistry.AgentStatus.Active,
            AgentRegistry.AgentStatus.Suspended
        );

        registry.updateStatus(agentId, AgentRegistry.AgentStatus.Suspended);

        AgentRegistry.AgentData memory data = registry.getAgent(agentId);
        assertEq(uint8(data.status), uint8(AgentRegistry.AgentStatus.Suspended));
    }

    function test_updateStatus_asAgentWallet() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        vm.prank(agentWallet);
        registry.updateStatus(agentId, AgentRegistry.AgentStatus.Pending);

        AgentRegistry.AgentData memory data = registry.getAgent(agentId);
        assertEq(uint8(data.status), uint8(AgentRegistry.AgentStatus.Pending));
    }

    function test_updateStatus_stranger_reverts() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        vm.prank(stranger);
        vm.expectRevert(
            abi.encodeWithSelector(AgentRegistry.NotAuthorized.selector, agentId, stranger)
        );
        registry.updateStatus(agentId, AgentRegistry.AgentStatus.Suspended);
    }

    function test_updateStatus_notFound_reverts() public {
        vm.expectRevert(
            abi.encodeWithSelector(AgentRegistry.AgentNotFound.selector, agentId)
        );
        registry.updateStatus(agentId, AgentRegistry.AgentStatus.Active);
    }

    // ── Attestation ──────────────────────────────────────────────────────

    function test_attestReputation() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        bytes32 evidence = keccak256("some evidence");
        uint256 score = 8500; // 85.00

        vm.expectEmit(true, false, false, true);
        emit ReputationAttested(agentId, evidence, score, block.timestamp);

        registry.attestReputation(agentId, evidence, score);

        (bytes32 evHash, uint256 s, uint256 ts) = registry.getAttestation(agentId);
        assertEq(evHash, evidence);
        assertEq(s, score);
        assertEq(ts, block.timestamp);
    }

    function test_attestReputation_notFound_reverts() public {
        vm.expectRevert(
            abi.encodeWithSelector(AgentRegistry.AgentNotFound.selector, agentId)
        );
        registry.attestReputation(agentId, keccak256("x"), 5000);
    }

    function test_attestReputation_onlyOwner() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");

        vm.prank(stranger);
        vm.expectRevert(
            abi.encodeWithSelector(
                bytes4(keccak256("OwnableUnauthorizedAccount(address)")),
                stranger
            )
        );
        registry.attestReputation(agentId, keccak256("x"), 5000);
    }

    function test_getAttestation_empty() public {
        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta");
        (bytes32 evHash, uint256 score, uint256 ts) = registry.getAttestation(agentId);
        assertEq(evHash, bytes32(0));
        assertEq(score, 0);
        assertEq(ts, 0);
    }

    // ── Multiple Agents ──────────────────────────────────────────────────

    function test_multipleAgents() public {
        bytes32 id2 = keccak256("test_agent_002");
        address wallet2 = vm.addr(3);

        registry.registerAgent(agentId, "Prosecutor", agentWallet, "ipfs://meta1");
        registry.registerAgent(id2, "Defense", wallet2, "ipfs://meta2");

        assertEq(registry.agentCount(), 2);
        assertEq(registry.agentIdAt(0), agentId);
        assertEq(registry.agentIdAt(1), id2);

        AgentRegistry.AgentData memory d1 = registry.getAgent(agentId);
        AgentRegistry.AgentData memory d2 = registry.getAgent(id2);
        assertEq(d1.name, "Prosecutor");
        assertEq(d2.name, "Defense");
    }
}
