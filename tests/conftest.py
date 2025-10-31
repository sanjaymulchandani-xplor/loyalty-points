"""Test configuration and fixtures."""

import pytest
from datetime import datetime, timedelta

from loyalty_engine.core.models import (
    Customer,
    LoyaltyProgram,
    Reward,
    RewardType,
    Tier,
    TierBenefit,
)
from loyalty_engine.core.service import LoyaltyService


@pytest.fixture
def sample_tier_benefits():
    """Sample tier benefits."""
    return [
        TierBenefit(
            name="Free Shipping",
            description="Free shipping on all orders",
            value="free",
        ),
        TierBenefit(
            name="Priority Support", description="24/7 priority customer support"
        ),
    ]


@pytest.fixture
def sample_tiers(sample_tier_benefits):
    """Sample loyalty program tiers."""
    return [
        Tier(
            name="Bronze",
            description="Entry level tier",
            points_required=0,
            points_multiplier=1.0,
            benefits=[],
        ),
        Tier(
            name="Silver",
            description="Mid level tier",
            points_required=1000,
            points_multiplier=1.5,
            benefits=sample_tier_benefits[:1],
        ),
        Tier(
            name="Gold",
            description="Premium tier",
            points_required=5000,
            points_multiplier=2.0,
            benefits=sample_tier_benefits,
        ),
    ]


@pytest.fixture
def sample_rewards():
    """Sample loyalty program rewards."""
    return [
        Reward(
            name="$5 Off",
            description="$5 discount on next purchase",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=500,
            value=5.00,
        ),
        Reward(
            name="10% Off",
            description="10% discount on next purchase",
            reward_type=RewardType.DISCOUNT_PERCENTAGE,
            points_cost=1000,
            value=10.0,
        ),
        Reward(
            name="Free Shipping",
            description="Free shipping on next order",
            reward_type=RewardType.FREE_SHIPPING,
            points_cost=200,
        ),
        Reward(
            name="Limited Time Offer",
            description="Special limited time reward",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=300,
            value=10.00,
            expires_at=datetime.now() + timedelta(days=30),
            usage_limit=100,
        ),
    ]


@pytest.fixture
def sample_program(sample_tiers, sample_rewards):
    """Sample loyalty program."""
    return LoyaltyProgram(
        name="Test Loyalty Program",
        description="A test loyalty program",
        points_per_dollar=1.0,
        points_expiry_months=12,
        tiers=sample_tiers,
        rewards=sample_rewards,
    )


@pytest.fixture
def loyalty_service(sample_program):
    """Loyalty service with sample program."""
    return LoyaltyService(sample_program)


@pytest.fixture
def sample_customer():
    """Sample customer."""
    return Customer(email="test@example.com", external_id="CUST001")


@pytest.fixture
def customer_with_points(sample_customer):
    """Customer with points."""
    sample_customer.points.add_points(2500)
    return sample_customer


@pytest.fixture
def high_tier_customer(sample_customer):
    """Customer with high tier points."""
    sample_customer.points.add_points(10000)
    return sample_customer
