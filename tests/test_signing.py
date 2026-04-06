import pytest
from eth_account import Account

from schemas.enums import Direction
from schemas.trade import TradeIntent
from trust.signing import sign_intent, verify_intent, hash_intent


@pytest.fixture
def wallet():
    return Account.create()


@pytest.fixture
def sample_intent():
    return TradeIntent(
        id="test-intent-001",
        tribunal_id="test-tribunal-001",
        direction=Direction.LONG,
        entry_price=67000.0,
        stop_price=65000.0,
        size=0.001,
    )


class TestSigning:
    def test_sign_intent(self, wallet, sample_intent):
        signed = sign_intent(sample_intent, wallet.key.hex())
        assert signed.intent_hash != ""
        assert signed.signature != ""
        assert signed.signer_address == wallet.address

    def test_verify_intent(self, wallet, sample_intent):
        signed = sign_intent(sample_intent, wallet.key.hex())
        assert verify_intent(signed, wallet.address)

    def test_reject_wrong_address(self, wallet, sample_intent):
        signed = sign_intent(sample_intent, wallet.key.hex())
        other_wallet = Account.create()
        assert not verify_intent(signed, other_wallet.address)

    def test_hash_intent_deterministic(self, sample_intent):
        h1 = hash_intent(sample_intent)
        h2 = hash_intent(sample_intent)
        assert h1 == h2
        assert len(h1) > 0

    def test_different_intents_different_hashes(self):
        intent1 = TradeIntent(
            tribunal_id="t1",
            direction=Direction.LONG,
            entry_price=67000.0,
            stop_price=65000.0,
            size=0.001,
        )
        intent2 = TradeIntent(
            tribunal_id="t2",
            direction=Direction.SHORT,
            entry_price=67000.0,
            stop_price=69000.0,
            size=0.002,
        )
        assert hash_intent(intent1) != hash_intent(intent2)
