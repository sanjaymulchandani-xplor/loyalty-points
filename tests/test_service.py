import pytest
from datetime import datetime, timedelta

from loyalty_engine.core.exceptions import (
    CustomerNotFoundError,
    InsufficientPointsError,
    InvalidRewardError,
)
from loyalty_engine.core.models import TransactionType


class TestLoyaltyService:
    def test_add_customer(self, loyalty_service, sample_customer):
        added_customer = loyalty_service.add_customer(sample_customer)

        assert added_customer.id == sample_customer.id
        assert added_customer.current_tier_id is not None  # Should get Bronze tier
        assert added_customer.last_activity is not None

    def test_get_customer(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)
        retrieved_customer = loyalty_service.get_customer(sample_customer.id)

        assert retrieved_customer.id == sample_customer.id

    def test_get_nonexistent_customer(self, loyalty_service):
        with pytest.raises(CustomerNotFoundError):
            loyalty_service.get_customer("nonexistent")

    def test_earn_points(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)

        transaction = loyalty_service.earn_points(
            customer_id=sample_customer.id, points=500, description="Test earn"
        )

        assert transaction.transaction_type == TransactionType.EARN
        assert transaction.points == 500
        assert sample_customer.points.current == 500
        assert sample_customer.points.lifetime == 500

    def test_earn_points_for_purchase(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)

        transaction = loyalty_service.earn_points_for_purchase(
            customer_id=sample_customer.id, purchase_amount=50.0
        )

        assert transaction.points == 50  # 1 point per dollar
        assert "Purchase of $50.00" in transaction.description

    def test_earn_points_with_tier_multiplier(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)

        # First earn enough points to reach Silver tier (1.5x multiplier)
        loyalty_service.earn_points(sample_customer.id, 1000)

        # Now make a purchase - should get 1.5x multiplier
        transaction = loyalty_service.earn_points_for_purchase(
            customer_id=sample_customer.id, purchase_amount=100.0
        )

        assert transaction.points == 150  # 100 * 1.5

    def test_redeem_reward(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)
        reward = loyalty_service.program.rewards[0]  # $5 Off reward (500 points)

        transaction = loyalty_service.redeem_reward(
            customer_id=customer_with_points.id, reward_id=reward.id
        )

        assert transaction.transaction_type == TransactionType.REDEEM
        assert transaction.points == -500
        assert transaction.reward_id == reward.id
        assert customer_with_points.points.current == 2000  # 2500 - 500
        assert reward.used_count == 1

    def test_redeem_reward_insufficient_points(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)
        reward = loyalty_service.program.rewards[0]  # 500 points required

        with pytest.raises(InsufficientPointsError):
            loyalty_service.redeem_reward(
                customer_id=sample_customer.id, reward_id=reward.id
            )

    def test_redeem_invalid_reward(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)

        with pytest.raises(InvalidRewardError):
            loyalty_service.redeem_reward(
                customer_id=customer_with_points.id, reward_id="invalid_reward_id"
            )

    def test_adjust_points_positive(self, loyalty_service, sample_customer):
        """Test positive points adjustment."""
        loyalty_service.add_customer(sample_customer)

        transaction = loyalty_service.adjust_points(
            customer_id=sample_customer.id, points=100, description="Bonus points"
        )

        assert transaction.transaction_type == TransactionType.ADJUST
        assert transaction.points == 100
        assert sample_customer.points.current == 100

    def test_adjust_points_negative(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)

        transaction = loyalty_service.adjust_points(
            customer_id=customer_with_points.id,
            points=-200,
            description="Points correction",
        )

        assert transaction.points == -200
        assert customer_with_points.points.current == 2300  # 2500 - 200

    def test_release_pending_points(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)

        # First earn pending points
        loyalty_service.earn_points(
            customer_id=sample_customer.id, points=500, pending=True
        )

        assert sample_customer.points.pending == 500
        assert sample_customer.points.current == 0

        # Release pending points
        transaction = loyalty_service.release_pending_points(
            customer_id=sample_customer.id, amount=300
        )

        assert transaction.points == 300
        assert sample_customer.points.pending == 200
        assert sample_customer.points.current == 300
        assert sample_customer.points.lifetime == 300

    def test_expire_points(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)

        transaction = loyalty_service.expire_points(
            customer_id=customer_with_points.id, amount=200
        )

        assert transaction.transaction_type == TransactionType.EXPIRE
        assert transaction.points == -200
        assert customer_with_points.points.current == 2300  # 2500 - 200
        assert customer_with_points.points.expired == 200

    def test_get_customer_transactions(self, loyalty_service, sample_customer):
        loyalty_service.add_customer(sample_customer)

        # Create some transactions
        loyalty_service.earn_points(sample_customer.id, 100)
        loyalty_service.earn_points(sample_customer.id, 200)
        loyalty_service.adjust_points(sample_customer.id, -50, "Adjustment")

        transactions = loyalty_service.get_customer_transactions(sample_customer.id)

        assert len(transactions) == 3
        # Should be ordered by created_at descending
        assert transactions[0].points == -50  # Latest transaction first

    def test_get_available_rewards(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)

        available_rewards = loyalty_service.get_available_rewards(
            customer_with_points.id
        )

        # Customer has 2500 points, should be able to afford several rewards
        assert len(available_rewards) > 0
        for reward in available_rewards:
            assert reward.points_cost <= customer_with_points.points.current
            assert reward.is_available()

    def test_calculate_tier_progress(self, loyalty_service, customer_with_points):
        loyalty_service.add_customer(customer_with_points)

        progress_info = loyalty_service.calculate_tier_progress(customer_with_points.id)

        assert "current_tier" in progress_info
        assert "current_points" in progress_info
        assert "progress" in progress_info
        assert progress_info["current_points"] == 2500

        # Should be in Silver tier with progress toward Gold
        assert progress_info["current_tier"] == "Silver"
        assert "next_tier" in progress_info
        assert progress_info["next_tier"] == "Gold"
