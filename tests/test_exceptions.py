import pytest

from loyalty_engine.core.exceptions import (
    CustomerNotFoundError,
    DuplicateTransactionError,
    ExpiredRewardError,
    InsufficientPointsError,
    InvalidRewardError,
    InvalidTierError,
    LoyaltyEngineError,
)


class TestExceptions:

    def test_loyalty_engine_error(self):
        error = LoyaltyEngineError("Test error", "TEST_CODE")

        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.code == "TEST_CODE"

    def test_insufficient_points_error(self):
        error = InsufficientPointsError(100, 50)

        assert error.required == 100
        assert error.available == 50
        assert "Required: 100, Available: 50" in str(error)
        assert error.code == "INSUFFICIENT_POINTS"

    def test_invalid_reward_error(self):
        error = InvalidRewardError("REWARD123", "Custom reason")

        assert error.reward_id == "REWARD123"
        assert "Custom reason" in str(error)
        assert error.code == "INVALID_REWARD"

    def test_expired_reward_error(self):
        error = ExpiredRewardError("REWARD123", "2024-01-01")

        assert error.reward_id == "REWARD123"
        assert error.expiry_date == "2024-01-01"
        assert "expired on 2024-01-01" in str(error)
        assert error.code == "EXPIRED_REWARD"

    def test_customer_not_found_error(self):
        error = CustomerNotFoundError("CUST123")

        assert error.customer_id == "CUST123"
        assert "Customer CUST123 not found" in str(error)
        assert error.code == "CUSTOMER_NOT_FOUND"

    def test_duplicate_transaction_error(self):
        error = DuplicateTransactionError("TXN123")

        assert error.transaction_id == "TXN123"
        assert "Transaction TXN123 already exists" in str(error)
        assert error.code == "DUPLICATE_TRANSACTION"
