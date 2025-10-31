"""Custom exceptions for the loyalty engine."""

from typing import Optional


class LoyaltyEngineError(Exception):
    """Base exception for all loyalty engine errors."""

    def __init__(self, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.code = code


class InsufficientPointsError(LoyaltyEngineError):
    """Raised when a customer doesn't have enough points for a transaction."""

    def __init__(self, required: int, available: int):
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient points. Required: {required}, Available: {available}",
            "INSUFFICIENT_POINTS",
        )


class InvalidRewardError(LoyaltyEngineError):
    """Raised when a reward is invalid or unavailable."""

    def __init__(self, reward_id: str, reason: str = "Reward not found or unavailable"):
        self.reward_id = reward_id
        super().__init__(f"Invalid reward {reward_id}: {reason}", "INVALID_REWARD")


class InvalidTierError(LoyaltyEngineError):
    """Raised when a tier operation is invalid."""

    def __init__(self, tier_name: str, reason: str = "Tier not found or invalid"):
        self.tier_name = tier_name
        super().__init__(f"Invalid tier {tier_name}: {reason}", "INVALID_TIER")


class ExpiredRewardError(LoyaltyEngineError):
    """Raised when trying to use an expired reward."""

    def __init__(self, reward_id: str, expiry_date: str):
        self.reward_id = reward_id
        self.expiry_date = expiry_date
        super().__init__(
            f"Reward {reward_id} expired on {expiry_date}", "EXPIRED_REWARD"
        )


class CustomerNotFoundError(LoyaltyEngineError):
    """Raised when a customer is not found."""

    def __init__(self, customer_id: str):
        self.customer_id = customer_id
        super().__init__(f"Customer {customer_id} not found", "CUSTOMER_NOT_FOUND")


class DuplicateTransactionError(LoyaltyEngineError):
    """Raised when a transaction ID is duplicated."""

    def __init__(self, transaction_id: str):
        self.transaction_id = transaction_id
        super().__init__(
            f"Transaction {transaction_id} already exists", "DUPLICATE_TRANSACTION"
        )


class InvalidLoyaltyProgramError(LoyaltyEngineError):
    """Raised when a loyalty program configuration is invalid."""

    def __init__(self, program_id: str, reason: str):
        self.program_id = program_id
        super().__init__(
            f"Invalid loyalty program {program_id}: {reason}", "INVALID_PROGRAM"
        )
