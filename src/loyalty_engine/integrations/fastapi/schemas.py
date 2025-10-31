"""FastAPI Pydantic models for loyalty engine."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field

from ...core.models import RewardType, TransactionType


class CreateCustomerRequest(BaseModel):
    """Request model for creating a customer."""

    email: Optional[str] = None
    external_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CustomerResponse(BaseModel):
    """Response model for customer data."""

    id: str
    email: Optional[str]
    external_id: Optional[str]
    current_points: int
    lifetime_points: int
    pending_points: int
    expired_points: int
    current_tier_id: Optional[str]
    current_tier_name: Optional[str]
    tier_progress: float
    joined_at: datetime
    last_activity: Optional[datetime]
    is_active: bool
    metadata: Dict[str, Any]


class EarnPointsRequest(BaseModel):
    """Request model for earning points."""

    customer_id: str
    points: int = Field(..., gt=0)
    description: Optional[str] = None
    reference_id: Optional[str] = None
    pending: bool = False


class EarnPointsForPurchaseRequest(BaseModel):
    """Request model for earning points based on purchase."""

    customer_id: str
    purchase_amount: float = Field(..., gt=0)
    description: Optional[str] = None
    reference_id: Optional[str] = None


class RedeemRewardRequest(BaseModel):
    """Request model for redeeming a reward."""

    customer_id: str
    reward_id: str


class AdjustPointsRequest(BaseModel):
    """Request model for adjusting points."""

    customer_id: str
    points: int
    description: str
    reference_id: Optional[str] = None


class ReleasePendingPointsRequest(BaseModel):
    """Request model for releasing pending points."""

    customer_id: str
    amount: Optional[int] = Field(None, gt=0)
    description: Optional[str] = None


class TransactionResponse(BaseModel):
    """Response model for transactions."""

    id: str
    customer_id: str
    transaction_type: TransactionType
    points: int
    description: Optional[str]
    reference_id: Optional[str]
    reward_id: Optional[str]
    metadata: Dict[str, Any]
    created_at: datetime


class TierResponse(BaseModel):
    """Response model for tiers."""

    id: str
    name: str
    description: Optional[str]
    points_required: int
    points_multiplier: float
    benefits: List[Dict[str, Any]]
    is_active: bool
    created_at: datetime


class RewardResponse(BaseModel):
    """Response model for rewards."""

    id: str
    name: str
    description: Optional[str]
    reward_type: RewardType
    points_cost: int
    value: Optional[Union[str, int, float, Decimal]]
    is_active: bool
    expires_at: Optional[datetime]
    usage_limit: Optional[int]
    used_count: int
    is_available: bool
    is_expired: bool
    metadata: Dict[str, Any]
    created_at: datetime


class LoyaltyProgramResponse(BaseModel):
    """Response model for loyalty programs."""

    id: str
    name: str
    description: Optional[str]
    is_active: bool
    points_per_dollar: float
    points_expiry_months: Optional[int]
    tier_reset_period: Optional[str]
    allow_negative_points: bool
    created_at: datetime


class TierProgressResponse(BaseModel):
    """Response model for tier progress."""

    current_tier: str
    current_points: int
    progress: float
    next_tier: Optional[str] = None
    points_needed: Optional[int] = None
    next_tier_points: Optional[int] = None


class CreateLoyaltyProgramRequest(BaseModel):
    """Request model for creating a loyalty program."""

    name: str
    description: Optional[str] = None
    points_per_dollar: float = Field(1.0, gt=0)
    points_expiry_months: Optional[int] = Field(None, gt=0)
    tier_reset_period: Optional[str] = "yearly"
    allow_negative_points: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CreateTierRequest(BaseModel):
    """Request model for creating a tier."""

    name: str
    description: Optional[str] = None
    points_required: int = Field(0, ge=0)
    points_multiplier: float = Field(1.0, gt=0)
    benefits: List[Dict[str, Any]] = Field(default_factory=list)


class CreateRewardRequest(BaseModel):
    """Request model for creating a reward."""

    name: str
    description: Optional[str] = None
    reward_type: RewardType
    points_cost: int = Field(..., gt=0)
    value: Optional[Union[str, int, float, Decimal]] = None
    expires_at: Optional[datetime] = None
    usage_limit: Optional[int] = Field(None, gt=0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str
    code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class SuccessResponse(BaseModel):
    """Generic success response."""

    message: str
    data: Optional[Dict[str, Any]] = None


class PaginatedResponse(BaseModel):
    """Paginated response model."""

    items: List[Dict[str, Any]]
    total: int
    page: int
    page_size: int
    total_pages: int


class CustomerStatsResponse(BaseModel):
    """Customer statistics response."""

    total_customers: int
    active_customers: int
    total_points_issued: int
    total_points_redeemed: int
    average_points_per_customer: float
    top_customers: List[Dict[str, Any]]


class ProgramStatsResponse(BaseModel):
    """Program statistics response."""

    total_transactions: int
    points_earned_today: int
    points_redeemed_today: int
    active_rewards_count: int
    most_popular_rewards: List[Dict[str, Any]]
    tier_distribution: Dict[str, int]
