from __future__ import annotations

import json

from eth_account import Account
from eth_account.messages import encode_typed_data

from config import get_settings
from logging_config import get_logger
from schemas.trade import TradeIntent

log = get_logger("signing")

DOMAIN = {
    "name": "TradeTribunal",
    "version": "1",
}

TRADE_INTENT_TYPE = {
    "TradeIntent": [
        {"name": "tribunal_id", "type": "string"},
        {"name": "asset", "type": "string"},
        {"name": "direction", "type": "string"},
        {"name": "entry_price", "type": "uint256"},
        {"name": "stop_price", "type": "uint256"},
        {"name": "size", "type": "uint256"},
        {"name": "timestamp", "type": "string"},
    ]
}


def _intent_to_message(intent: TradeIntent) -> dict:
    return {
        "tribunal_id": intent.tribunal_id,
        "asset": intent.asset,
        "direction": intent.direction.value,
        "entry_price": int(intent.entry_price * 100),  # 2 decimal fixed point
        "stop_price": int(intent.stop_price * 100),
        "size": int(intent.size * 1_000_000),  # 6 decimal fixed point
        "timestamp": intent.timestamp.isoformat(),
    }


def get_domain() -> dict:
    settings = get_settings()
    return {**DOMAIN, "chainId": settings.chain_id}


def sign_intent(intent: TradeIntent, private_key: str) -> TradeIntent:
    domain = get_domain()
    message = _intent_to_message(intent)

    signable = encode_typed_data(
        domain_data=domain,
        message_types=TRADE_INTENT_TYPE,
        message_data=message,
    )

    signed = Account.sign_message(signable, private_key=private_key)

    intent = intent.model_copy()
    intent.intent_hash = signed.message_hash.hex()
    intent.signature = signed.signature.hex()
    intent.signer_address = Account.from_key(private_key).address

    log.info(
        "intent_signed",
        intent_id=intent.id,
        signer=intent.signer_address,
        hash=intent.intent_hash[:16] + "...",
    )

    return intent


def verify_intent(intent: TradeIntent, expected_address: str) -> bool:
    domain = get_domain()
    message = _intent_to_message(intent)

    signable = encode_typed_data(
        domain_data=domain,
        message_types=TRADE_INTENT_TYPE,
        message_data=message,
    )

    recovered = Account.recover_message(signable, signature=bytes.fromhex(intent.signature))
    valid = recovered.lower() == expected_address.lower()

    log.info(
        "intent_verified",
        intent_id=intent.id,
        valid=valid,
        recovered=recovered,
        expected=expected_address,
    )

    return valid


def hash_intent(intent: TradeIntent) -> str:
    from eth_account._utils.signing import hash_of_signed_transaction
    from eth_hash.auto import keccak

    domain = get_domain()
    message = _intent_to_message(intent)

    signable = encode_typed_data(
        domain_data=domain,
        message_types=TRADE_INTENT_TYPE,
        message_data=message,
    )

    return keccak(signable.header + signable.body).hex()
