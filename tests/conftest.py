import pytest
from eth_account import Account


@pytest.fixture
def test_wallet():
    return Account.create()


@pytest.fixture
def mock_context_bullish():
    return {"scenario": "bullish"}


@pytest.fixture
def mock_context_bearish():
    return {"scenario": "bearish"}


@pytest.fixture
def mock_context_blackout():
    return {"scenario": "blackout"}


@pytest.fixture
def mock_context_conflicting():
    return {"scenario": "conflicting"}
