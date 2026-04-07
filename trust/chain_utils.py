"""Shared Web3 utilities for Base Sepolia chain interactions."""

from __future__ import annotations

import json
from pathlib import Path

from web3 import AsyncWeb3
from web3.providers import AsyncHTTPProvider

from config import get_settings
from logging_config import get_logger

log = get_logger("chain_utils")

_ABI_PATH = Path(__file__).resolve().parent.parent / "contracts" / "abi" / "AgentRegistry.json"


def get_web3() -> AsyncWeb3:
    settings = get_settings()
    return AsyncWeb3(AsyncHTTPProvider(settings.base_sepolia_rpc_url))


def load_abi() -> list:
    with open(_ABI_PATH) as f:
        return json.load(f)


def get_registry_contract(w3: AsyncWeb3 | None = None):
    settings = get_settings()
    if not settings.agent_registry_address:
        raise ValueError("AGENT_REGISTRY_ADDRESS not set — deploy the contract first")

    if w3 is None:
        w3 = get_web3()

    abi = load_abi()
    return w3.eth.contract(
        address=AsyncWeb3.to_checksum_address(settings.agent_registry_address),
        abi=abi,
    )


async def send_tx(w3: AsyncWeb3, fn, *, private_key: str):
    """Build, sign, send a contract write call and wait for the receipt."""
    settings = get_settings()
    account = w3.eth.account.from_key(private_key)

    tx = await fn.build_transaction(
        {
            "from": account.address,
            "nonce": await w3.eth.get_transaction_count(account.address),
            "chainId": settings.chain_id,
        }
    )

    signed = account.sign_transaction(tx)
    tx_hash = await w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = await w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
    log.info("tx_confirmed", tx_hash=tx_hash.hex(), status=receipt["status"])
    return receipt
