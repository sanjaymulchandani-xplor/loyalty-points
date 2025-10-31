"""Core models for the loyalty engine."""

from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

from pydantic import BaseModel, Field, validator

from .exceptions import (
    ExpiredRewardError,
    InsufficientPointsError,
    InvalidRewardError,
    InvalidTierError,
)


class TransactionType(str, Enum):
    """Types of point transactions."""

    EARN = "earn"
    REDEEM = "redeem"
    EXPIRE = "expire"
    ADJUST = "adjust"
    BONUS = "bonus"


class RewardType(str, Enum):
    """Types of rewards."""

    DISCOUNT_PERCENTAGE = "discount_percentage"
    DISCOUNT_FIXED = "discount_fixed"
    FREE_SHIPPING = "free_shipping"
    FREE_PRODUCT = "free_product"
    CASHBACK = "cashback"
    CUSTOM = "custom"


class TierBenefit(BaseModel):
    """Represents a benefit available at a specific tier."""

    name: str = Field(..., description="Name of the benefit")
    description: str = Field(..., description="Description of the benefit")
    value: Optional[Union[str, int, float]] = Field(
        None, description="Value of the benefit"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional benefit data"
    )


class Tier(BaseModel):
    """Represents a loyalty program tier."""

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique tier identifier"
    )
    name: str = Field(..., description="Name of the tier")
    description: Optional[str] = Field(None, description="Description of the tier")
    points_required: int = Field(
        0, ge=0, description="Points required to reach this tier"
    )
    points_multiplier: float = Field(1.0, gt=0, description="Points earning multiplier")
    benefits: List[TierBenefit] = Field(
        default_factory=list, description="Tier benefits"
    )
    is_active: bool = Field(True, description="Whether the tier is active")
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class Reward(BaseModel):
    """Represents a loyalty reward."""

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique reward identifier"
    )
    name: str = Field(..., description="Name of the reward")
    description: Optional[str] = Field(None, description="Description of the reward")
    reward_type: RewardType = Field(..., description="Type of reward")
    points_cost: int = Field(..., gt=0, description="Points required to redeem")
    value: Optional[Union[str, int, float, Decimal]] = Field(
        None, description="Reward value"
    )
    is_active: bool = Field(True, description="Whether the reward is active")
    expires_at: Optional[datetime] = Field(None, description="When the reward expires")
    usage_limit: Optional[int] = Field(None, ge=0, description="Maximum usage limit")
    used_count: int = Field(0, ge=0, description="Number of times used")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional reward data"
    )
    created_at: datetime = Field(default_factory=datetime.now)

    @validator("expires_at")
    def validate_expiry(cls, v):
        if v and v < datetime.now():
            raise ValueError("Expiry date cannot be in the past")
        return v

    def is_expired(self) -> bool:
        """Check if the reward is expired."""
        return self.expires_at is not None and self.expires_at < datetime.now()

    def is_available(self) -> bool:
        """Check if the reward is available for redemption."""
        if not self.is_active:
            return False
        if self.is_expired():
            return False
        if self.usage_limit and self.used_count >= self.usage_limit:
            return False
        return True

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), Decimal: lambda v: float(v)}


class Points(BaseModel):
    """Represents customer points."""

    current: int = Field(0, ge=0, description="Current available points")
    lifetime: int = Field(0, ge=0, description="Total lifetime points earned")
    pending: int = Field(0, ge=0, description="Pending points (not yet available)")
    expired: int = Field(0, ge=0, description="Total expired points")

    def add_points(self, amount: int, pending: bool = False) -> None:
        """Add points to the customer's account."""
        if amount <= 0:
            raise ValueError("Points amount must be positive")

        if pending:
            self.pending += amount
        else:
            self.current += amount
            self.lifetime += amount

    def redeem_points(self, amount: int) -> None:
        """Redeem points from the customer's account."""
        if amount <= 0:
            raise ValueError("Points amount must be positive")

        if self.current < amount:
            raise InsufficientPointsError(amount, self.current)

        self.current -= amount

    def expire_points(self, amount: int) -> None:
        """Expire points from the customer's account."""
        if amount <= 0:
            raise ValueError("Points amount must be positive")

        expired_amount = min(amount, self.current)
        self.current -= expired_amount
        self.expired += expired_amount

    def release_pending_points(self, amount: Optional[int] = None) -> int:
        """Release pending points to current points."""
        if amount is None:
            amount = self.pending
        else:
            amount = min(amount, self.pending)

        self.pending -= amount
        self.current += amount
        self.lifetime += amount
        return amount


class Transaction(BaseModel):
    """Represents a point transaction."""

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique transaction ID"
    )
    customer_id: str = Field(..., description="Customer identifier")
    transaction_type: TransactionType = Field(..., description="Type of transaction")
    points: int = Field(..., description="Points amount (positive or negative)")
    description: Optional[str] = Field(None, description="Transaction description")
    reference_id: Optional[str] = Field(None, description="External reference ID")
    reward_id: Optional[str] = Field(None, description="Associated reward ID")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional transaction data"
    )
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class Customer(BaseModel):
    """Represents a loyalty program customer."""

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique customer identifier"
    )
    email: Optional[str] = Field(None, description="Customer email")
    external_id: Optional[str] = Field(None, description="External customer ID")
    points: Points = Field(default_factory=Points, description="Customer points")
    current_tier_id: Optional[str] = Field(None, description="Current tier ID")
    tier_progress: float = Field(
        0.0, ge=0.0, le=1.0, description="Progress to next tier (0-1)"
    )
    joined_at: datetime = Field(default_factory=datetime.now)
    last_activity: Optional[datetime] = Field(
        None, description="Last activity timestamp"
    )
    is_active: bool = Field(True, description="Whether customer is active")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional customer data"
    )

    def update_activity(self) -> None:
        """Update the last activity timestamp."""
        self.last_activity = datetime.now()

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class LoyaltyProgram(BaseModel):
    """Represents a loyalty program configuration."""

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique program identifier"
    )
    name: str = Field(..., description="Program name")
    description: Optional[str] = Field(None, description="Program description")
    is_active: bool = Field(True, description="Whether the program is active")
    points_per_dollar: float = Field(
        1.0, gt=0, description="Points earned per dollar spent"
    )
    points_expiry_months: Optional[int] = Field(
        None, ge=1, description="Points expiry in months"
    )
    tier_reset_period: Optional[str] = Field("yearly", description="Tier reset period")
    allow_negative_points: bool = Field(
        False, description="Allow negative point balances"
    )
    tiers: List[Tier] = Field(default_factory=list, description="Program tiers")
    rewards: List[Reward] = Field(default_factory=list, description="Available rewards")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional program data"
    )
    created_at: datetime = Field(default_factory=datetime.now)

    def get_tier_by_points(self, points: int) -> Optional[Tier]:
        """Get the appropriate tier for a given point total."""
        eligible_tiers = [
            tier
            for tier in self.tiers
            if tier.is_active and tier.points_required <= points
        ]

        if not eligible_tiers:
            return None

        return max(eligible_tiers, key=lambda t: t.points_required)

    def get_tier_by_id(self, tier_id: str) -> Optional[Tier]:
        """Get tier by ID."""
        for tier in self.tiers:
            if tier.id == tier_id:
                return tier
        return None

    def get_reward_by_id(self, reward_id: str) -> Optional[Reward]:
        """Get reward by ID."""
        for reward in self.rewards:
            if reward.id == reward_id:
                return reward
        return None

    def calculate_points_for_amount(self, amount: float) -> int:
        """Calculate points earned for a purchase amount."""
        return int(amount * self.points_per_dollar)

    def update_customer_tier(self, customer: Customer) -> Optional[Tier]:
        """Update customer's tier based on their points."""
        new_tier = self.get_tier_by_points(customer.points.lifetime)

        if new_tier:
            customer.current_tier_id = new_tier.id

            # Calculate progress to next tier
            next_tier = self.get_next_tier(new_tier)
            if next_tier:
                points_needed = next_tier.points_required - customer.points.lifetime
                total_gap = next_tier.points_required - new_tier.points_required
                customer.tier_progress = max(0, 1 - (points_needed / total_gap))
            else:
                customer.tier_progress = 1.0

        return new_tier

    def get_next_tier(self, current_tier: Tier) -> Optional[Tier]:
        """Get the next tier after the current one."""
        active_tiers = [t for t in self.tiers if t.is_active]
        higher_tiers = [
            t for t in active_tiers if t.points_required > current_tier.points_required
        ]

        if not higher_tiers:
            return None

        return min(higher_tiers, key=lambda t: t.points_required)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
