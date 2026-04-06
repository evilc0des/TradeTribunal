from __future__ import annotations

from eth_account import Account

from config import get_settings
from logging_config import get_logger

log = get_logger("wallet")


def get_wallet() -> Account:
    settings = get_settings()
    if settings.wallet_private_key:
        account = Account.from_key(settings.wallet_private_key)
        log.info("wallet_loaded", address=account.address)
        return account

    # Generate a new dev wallet
    account = Account.create()
    log.warning(
        "wallet_generated",
        address=account.address,
        note="Set WALLET_PRIVATE_KEY in .env to persist",
    )
    return account


def get_wallet_address() -> str:
    return get_wallet().address
