"""Service layer for loyalty program operations."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union

from .exceptions import (
    CustomerNotFoundError,
    DuplicateTransactionError,
    ExpiredRewardError,
    InsufficientPointsError,
    InvalidRewardError,
)
from .models import (
    Customer,
    LoyaltyProgram,
    Points,
    Reward,
    Tier,
    Transaction,
    TransactionType,
)


class LoyaltyService:
    """Service class for loyalty program operations."""

    def __init__(self, program: LoyaltyProgram):
        """Initialize the loyalty service with a program."""
        self.program = program
        self._customers: Dict[str, Customer] = {}
        self._transactions: List[Transaction] = []

    def add_customer(self, customer: Customer) -> Customer:
        """Add a customer to the loyalty program."""
        self._customers[customer.id] = customer

        # Set initial tier
        self.program.update_customer_tier(customer)
        customer.update_activity()

        return customer

    def get_customer(self, customer_id: str) -> Customer:
        """Get a customer by ID."""
        if customer_id not in self._customers:
            raise CustomerNotFoundError(customer_id)
        return self._customers[customer_id]

    def earn_points(
        self,
        customer_id: str,
        points: int,
        description: Optional[str] = None,
        reference_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
        pending: bool = False,
    ) -> Transaction:
        """Award points to a customer."""
        customer = self.get_customer(customer_id)

        # Create transaction
        transaction = Transaction(
            id=transaction_id or Transaction.__fields__["id"].default_factory(),
            customer_id=customer_id,
            transaction_type=TransactionType.EARN,
            points=points,
            description=description or f"Earned {points} points",
            reference_id=reference_id,
        )

        # Check for duplicate transaction
        if any(t.id == transaction.id for t in self._transactions):
            raise DuplicateTransactionError(transaction.id)

        # Add points to customer
        customer.points.add_points(points, pending=pending)

        # Update tier if points are not pending
        if not pending:
            old_tier_id = customer.current_tier_id
            new_tier = self.program.update_customer_tier(customer)

            if new_tier and new_tier.id != old_tier_id:
                # Customer tier upgraded
                transaction.metadata["tier_upgrade"] = {
                    "old_tier": old_tier_id,
                    "new_tier": new_tier.id,
                    "tier_name": new_tier.name,
                }

        customer.update_activity()
        self._transactions.append(transaction)

        return transaction

    def earn_points_for_purchase(
        self,
        customer_id: str,
        purchase_amount: float,
        description: Optional[str] = None,
        reference_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
    ) -> Transaction:
        """Award points based on purchase amount."""
        points = self.program.calculate_points_for_amount(purchase_amount)

        # Apply tier multiplier if customer has a tier
        customer = self.get_customer(customer_id)
        if customer.current_tier_id:
            tier = self.program.get_tier_by_id(customer.current_tier_id)
            if tier:
                points = int(points * tier.points_multiplier)

        return self.earn_points(
            customer_id=customer_id,
            points=points,
            description=description or f"Purchase of ${purchase_amount:.2f}",
            reference_id=reference_id,
            transaction_id=transaction_id,
        )

    def redeem_reward(
        self,
        customer_id: str,
        reward_id: str,
        transaction_id: Optional[str] = None,
    ) -> Transaction:
        """Redeem a reward for a customer."""
        customer = self.get_customer(customer_id)
        reward = self.program.get_reward_by_id(reward_id)

        if not reward:
            raise InvalidRewardError(reward_id)

        if not reward.is_available():
            if reward.is_expired():
                expiry_str = (
                    reward.expires_at.isoformat() if reward.expires_at else "unknown"
                )
                raise ExpiredRewardError(reward_id, expiry_str)
            else:
                raise InvalidRewardError(reward_id, "Reward is not available")

        # Check if customer has enough points
        if customer.points.current < reward.points_cost:
            raise InsufficientPointsError(reward.points_cost, customer.points.current)

        # Create transaction
        transaction = Transaction(
            id=transaction_id or Transaction.__fields__["id"].default_factory(),
            customer_id=customer_id,
            transaction_type=TransactionType.REDEEM,
            points=-reward.points_cost,
            description=f"Redeemed reward: {reward.name}",
            reward_id=reward_id,
        )

        # Check for duplicate transaction
        if any(t.id == transaction.id for t in self._transactions):
            raise DuplicateTransactionError(transaction.id)

        # Redeem points
        customer.points.redeem_points(reward.points_cost)

        # Update reward usage
        reward.used_count += 1

        customer.update_activity()
        self._transactions.append(transaction)

        return transaction

    def adjust_points(
        self,
        customer_id: str,
        points: int,
        description: str,
        reference_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
    ) -> Transaction:
        """Manually adjust customer points (positive or negative)."""
        customer = self.get_customer(customer_id)

        # Check if negative adjustment would result in negative balance
        if points < 0 and not self.program.allow_negative_points:
            if customer.points.current + points < 0:
                raise InsufficientPointsError(abs(points), customer.points.current)

        # Create transaction
        transaction = Transaction(
            id=transaction_id or Transaction.__fields__["id"].default_factory(),
            customer_id=customer_id,
            transaction_type=TransactionType.ADJUST,
            points=points,
            description=description,
            reference_id=reference_id,
        )

        # Check for duplicate transaction
        if any(t.id == transaction.id for t in self._transactions):
            raise DuplicateTransactionError(transaction.id)

        # Adjust points
        if points > 0:
            customer.points.add_points(points)
            # Update tier
            self.program.update_customer_tier(customer)
        else:
            customer.points.redeem_points(abs(points))

        customer.update_activity()
        self._transactions.append(transaction)

        return transaction

    def release_pending_points(
        self,
        customer_id: str,
        amount: Optional[int] = None,
        description: Optional[str] = None,
        transaction_id: Optional[str] = None,
    ) -> Transaction:
        """Release pending points to available points."""
        customer = self.get_customer(customer_id)

        released_amount = customer.points.release_pending_points(amount)

        if released_amount == 0:
            raise ValueError("No pending points to release")

        # Create transaction
        transaction = Transaction(
            id=transaction_id or Transaction.__fields__["id"].default_factory(),
            customer_id=customer_id,
            transaction_type=TransactionType.EARN,
            points=released_amount,
            description=description or f"Released {released_amount} pending points",
        )

        # Update tier
        self.program.update_customer_tier(customer)

        customer.update_activity()
        self._transactions.append(transaction)

        return transaction

    def expire_points(
        self,
        customer_id: str,
        amount: int,
        description: Optional[str] = None,
        transaction_id: Optional[str] = None,
    ) -> Transaction:
        """Expire points for a customer."""
        customer = self.get_customer(customer_id)

        actual_expired = min(amount, customer.points.current)

        # Create transaction
        transaction = Transaction(
            id=transaction_id or Transaction.__fields__["id"].default_factory(),
            customer_id=customer_id,
            transaction_type=TransactionType.EXPIRE,
            points=-actual_expired,
            description=description or f"Expired {actual_expired} points",
        )

        # Expire points
        customer.points.expire_points(actual_expired)

        customer.update_activity()
        self._transactions.append(transaction)

        return transaction

    def get_customer_transactions(
        self,
        customer_id: str,
        limit: Optional[int] = None,
        transaction_type: Optional[TransactionType] = None,
    ) -> List[Transaction]:
        """Get transactions for a customer."""
        transactions = [t for t in self._transactions if t.customer_id == customer_id]

        if transaction_type:
            transactions = [
                t for t in transactions if t.transaction_type == transaction_type
            ]

        # Sort by created_at descending
        transactions.sort(key=lambda t: t.created_at, reverse=True)

        if limit:
            transactions = transactions[:limit]

        return transactions

    def get_available_rewards(self, customer_id: str) -> List[Reward]:
        """Get rewards available to a customer."""
        customer = self.get_customer(customer_id)

        available_rewards = []
        for reward in self.program.rewards:
            if reward.is_available() and customer.points.current >= reward.points_cost:
                available_rewards.append(reward)

        return available_rewards

    def get_customer_tier_benefits(self, customer_id: str) -> List[str]:
        """Get current tier benefits for a customer."""
        customer = self.get_customer(customer_id)

        if not customer.current_tier_id:
            return []

        tier = self.program.get_tier_by_id(customer.current_tier_id)
        if not tier:
            return []

        return [benefit.name for benefit in tier.benefits]

    def calculate_tier_progress(
        self, customer_id: str
    ) -> Dict[str, Union[str, int, float]]:
        """Calculate customer's tier progress."""
        customer = self.get_customer(customer_id)

        current_tier = None
        if customer.current_tier_id:
            current_tier = self.program.get_tier_by_id(customer.current_tier_id)

        next_tier = None
        if current_tier:
            next_tier = self.program.get_next_tier(current_tier)

        progress_info = {
            "current_tier": current_tier.name if current_tier else "No Tier",
            "current_points": customer.points.lifetime,
            "progress": customer.tier_progress,
        }

        if next_tier:
            points_needed = next_tier.points_required - customer.points.lifetime
            progress_info.update(
                {
                    "next_tier": next_tier.name,
                    "points_needed": max(0, points_needed),
                    "next_tier_points": next_tier.points_required,
                }
            )

        return progress_info
