import pytest
from datetime import datetime, timedelta

from loyalty_engine.core.exceptions import InsufficientPointsError
from loyalty_engine.core.models import (
    Customer,
    LoyaltyProgram,
    Points,
    Reward,
    RewardType,
    Tier,
    TierBenefit,
    Transaction,
    TransactionType,
)


class TestPoints:
    def test_add_points(self):
        points = Points()
        points.add_points(100)

        assert points.current == 100
        assert points.lifetime == 100
        assert points.pending == 0

    def test_add_pending_points(self):
        points = Points()
        points.add_points(100, pending=True)

        assert points.current == 0
        assert points.lifetime == 0
        assert points.pending == 100

    def test_redeem_points(self):
        points = Points()
        points.add_points(100)
        points.redeem_points(50)

        assert points.current == 50
        assert points.lifetime == 100

    def test_redeem_insufficient_points(self):
        points = Points()
        points.add_points(50)

        with pytest.raises(InsufficientPointsError):
            points.redeem_points(100)

    def test_expire_points(self):
        points = Points()
        points.add_points(100)
        points.expire_points(30)

        assert points.current == 70
        assert points.expired == 30

    def test_release_pending_points(self):
        points = Points()
        points.add_points(100, pending=True)
        released = points.release_pending_points(50)

        assert released == 50
        assert points.pending == 50
        assert points.current == 50
        assert points.lifetime == 50


class TestReward:
    def test_is_available_active_reward(self):
        reward = Reward(
            name="Test Reward",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=100,
            is_active=True,
        )

        assert reward.is_available()

    def test_is_available_inactive_reward(self):
        reward = Reward(
            name="Test Reward",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=100,
            is_active=False,
        )

        assert not reward.is_available()

    def test_is_available_expired_reward(self):
        reward = Reward(
            name="Test Reward",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=100,
            expires_at=datetime.now() - timedelta(days=1),
        )

        assert not reward.is_available()

    def test_is_available_usage_limit_reached(self):
        reward = Reward(
            name="Test Reward",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=100,
            usage_limit=5,
            used_count=5,
        )

        assert not reward.is_available()


class TestLoyaltyProgram:

    def test_get_tier_by_points(self, sample_program):
        # No tier for 0 points (Bronze has 0 requirement but test with higher points)
        tier = sample_program.get_tier_by_points(500)
        assert tier.name == "Bronze"

        # Silver tier
        tier = sample_program.get_tier_by_points(1500)
        assert tier.name == "Silver"

        # Gold tier
        tier = sample_program.get_tier_by_points(10000)
        assert tier.name == "Gold"

    def test_calculate_points_for_amount(self, sample_program):
        points = sample_program.calculate_points_for_amount(25.50)
        assert points == 25  # 1 point per dollar, rounded down

    def test_update_customer_tier(self, sample_program, sample_customer):
        # Start with no tier
        assert sample_customer.current_tier_id is None

        # Add points and update tier
        sample_customer.points.add_points(1200)
        tier = sample_program.update_customer_tier(sample_customer)

        assert tier.name == "Silver"
        assert sample_customer.current_tier_id == tier.id
        assert sample_customer.tier_progress > 0

    def test_get_next_tier(self, sample_program):
        bronze_tier = sample_program.tiers[0]  # Bronze
        silver_tier = sample_program.tiers[1]  # Silver
        gold_tier = sample_program.tiers[2]  # Gold

        next_tier = sample_program.get_next_tier(bronze_tier)
        assert next_tier.name == "Silver"

        next_tier = sample_program.get_next_tier(silver_tier)
        assert next_tier.name == "Gold"

        next_tier = sample_program.get_next_tier(gold_tier)
        assert next_tier is None  # No tier above Gold


class TestCustomer:
    def test_customer_creation(self):
        customer = Customer(email="test@example.com", external_id="CUST001")

        assert customer.email == "test@example.com"
        assert customer.external_id == "CUST001"
        assert customer.points.current == 0
        assert customer.is_active

    def test_update_activity(self, sample_customer):
        original_activity = sample_customer.last_activity
        sample_customer.update_activity()

        assert sample_customer.last_activity != original_activity
        assert sample_customer.last_activity is not None
