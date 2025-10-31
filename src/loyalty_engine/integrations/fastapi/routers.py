"""FastAPI routers for loyalty engine."""

from typing import List, Optional

try:
    from fastapi import APIRouter, Depends, HTTPException, Query, status
    from fastapi.responses import JSONResponse

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from ...core.exceptions import (
    CustomerNotFoundError,
    DuplicateTransactionError,
    InsufficientPointsError,
    InvalidRewardError,
    LoyaltyEngineError,
)
from ...core.models import LoyaltyProgram
from ...core.service import LoyaltyService

if FASTAPI_AVAILABLE:
    from .dependencies import get_loyalty_service
    from .schemas import (
        AdjustPointsRequest,
        CreateCustomerRequest,
        CustomerResponse,
        CustomerStatsResponse,
        EarnPointsForPurchaseRequest,
        EarnPointsRequest,
        ErrorResponse,
        PaginatedResponse,
        ProgramStatsResponse,
        RedeemRewardRequest,
        ReleasePendingPointsRequest,
        RewardResponse,
        SuccessResponse,
        TierProgressResponse,
        TierResponse,
        TransactionResponse,
    )

    def create_loyalty_router(service: LoyaltyService) -> APIRouter:
        """Create a FastAPI router for loyalty operations."""
        router = APIRouter(prefix="/loyalty", tags=["loyalty"])

        @router.exception_handler(LoyaltyEngineError)
        async def loyalty_exception_handler(request, exc: LoyaltyEngineError):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=ErrorResponse(error=exc.message, code=exc.code).dict(),
            )

        @router.exception_handler(CustomerNotFoundError)
        async def customer_not_found_handler(request, exc: CustomerNotFoundError):
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content=ErrorResponse(
                    error=f"Customer {exc.customer_id} not found",
                    code="CUSTOMER_NOT_FOUND",
                ).dict(),
            )

        @router.exception_handler(InsufficientPointsError)
        async def insufficient_points_handler(request, exc: InsufficientPointsError):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=ErrorResponse(
                    error=f"Insufficient points. Required: {exc.required}, Available: {exc.available}",
                    code="INSUFFICIENT_POINTS",
                ).dict(),
            )

        @router.post(
            "/customers",
            response_model=CustomerResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Create a new customer",
        )
        async def create_customer(request: CreateCustomerRequest):
            """Create a new customer in the loyalty program."""
            from ...core.models import Customer

            customer = Customer(
                email=request.email,
                external_id=request.external_id,
                metadata=request.metadata,
            )

            customer = service.add_customer(customer)

            return CustomerResponse(
                id=customer.id,
                email=customer.email,
                external_id=customer.external_id,
                current_points=customer.points.current,
                lifetime_points=customer.points.lifetime,
                pending_points=customer.points.pending,
                expired_points=customer.points.expired,
                current_tier_id=customer.current_tier_id,
                current_tier_name=None,  # TODO: Get tier name
                tier_progress=customer.tier_progress,
                joined_at=customer.joined_at,
                last_activity=customer.last_activity,
                is_active=customer.is_active,
                metadata=customer.metadata,
            )

        @router.get(
            "/customers/{customer_id}",
            response_model=CustomerResponse,
            summary="Get customer details",
        )
        async def get_customer(customer_id: str):
            """Get customer details by ID."""
            customer = service.get_customer(customer_id)

            tier_name = None
            if customer.current_tier_id:
                tier = service.program.get_tier_by_id(customer.current_tier_id)
                tier_name = tier.name if tier else None

            return CustomerResponse(
                id=customer.id,
                email=customer.email,
                external_id=customer.external_id,
                current_points=customer.points.current,
                lifetime_points=customer.points.lifetime,
                pending_points=customer.points.pending,
                expired_points=customer.points.expired,
                current_tier_id=customer.current_tier_id,
                current_tier_name=tier_name,
                tier_progress=customer.tier_progress,
                joined_at=customer.joined_at,
                last_activity=customer.last_activity,
                is_active=customer.is_active,
                metadata=customer.metadata,
            )

        @router.post(
            "/points/earn",
            response_model=TransactionResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Award points to customer",
        )
        async def earn_points(request: EarnPointsRequest):
            """Award points to a customer."""
            transaction = service.earn_points(
                customer_id=request.customer_id,
                points=request.points,
                description=request.description,
                reference_id=request.reference_id,
                pending=request.pending,
            )

            return TransactionResponse(
                id=transaction.id,
                customer_id=transaction.customer_id,
                transaction_type=transaction.transaction_type,
                points=transaction.points,
                description=transaction.description,
                reference_id=transaction.reference_id,
                reward_id=transaction.reward_id,
                metadata=transaction.metadata,
                created_at=transaction.created_at,
            )

        @router.post(
            "/points/earn-for-purchase",
            response_model=TransactionResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Award points for purchase",
        )
        async def earn_points_for_purchase(request: EarnPointsForPurchaseRequest):
            """Award points based on purchase amount."""
            transaction = service.earn_points_for_purchase(
                customer_id=request.customer_id,
                purchase_amount=request.purchase_amount,
                description=request.description,
                reference_id=request.reference_id,
            )

            return TransactionResponse(
                id=transaction.id,
                customer_id=transaction.customer_id,
                transaction_type=transaction.transaction_type,
                points=transaction.points,
                description=transaction.description,
                reference_id=transaction.reference_id,
                reward_id=transaction.reward_id,
                metadata=transaction.metadata,
                created_at=transaction.created_at,
            )

        @router.post(
            "/rewards/redeem",
            response_model=TransactionResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Redeem a reward",
        )
        async def redeem_reward(request: RedeemRewardRequest):
            """Redeem a reward for a customer."""
            transaction = service.redeem_reward(
                customer_id=request.customer_id, reward_id=request.reward_id
            )

            return TransactionResponse(
                id=transaction.id,
                customer_id=transaction.customer_id,
                transaction_type=transaction.transaction_type,
                points=transaction.points,
                description=transaction.description,
                reference_id=transaction.reference_id,
                reward_id=transaction.reward_id,
                metadata=transaction.metadata,
                created_at=transaction.created_at,
            )

        @router.post(
            "/points/adjust",
            response_model=TransactionResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Manually adjust customer points",
        )
        async def adjust_points(request: AdjustPointsRequest):
            """Manually adjust customer points."""
            transaction = service.adjust_points(
                customer_id=request.customer_id,
                points=request.points,
                description=request.description,
                reference_id=request.reference_id,
            )

            return TransactionResponse(
                id=transaction.id,
                customer_id=transaction.customer_id,
                transaction_type=transaction.transaction_type,
                points=transaction.points,
                description=transaction.description,
                reference_id=transaction.reference_id,
                reward_id=transaction.reward_id,
                metadata=transaction.metadata,
                created_at=transaction.created_at,
            )

        @router.post(
            "/points/release-pending",
            response_model=TransactionResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Release pending points",
        )
        async def release_pending_points(request: ReleasePendingPointsRequest):
            """Release pending points to available points."""
            transaction = service.release_pending_points(
                customer_id=request.customer_id,
                amount=request.amount,
                description=request.description,
            )

            return TransactionResponse(
                id=transaction.id,
                customer_id=transaction.customer_id,
                transaction_type=transaction.transaction_type,
                points=transaction.points,
                description=transaction.description,
                reference_id=transaction.reference_id,
                reward_id=transaction.reward_id,
                metadata=transaction.metadata,
                created_at=transaction.created_at,
            )

        @router.get(
            "/customers/{customer_id}/transactions",
            response_model=List[TransactionResponse],
            summary="Get customer transactions",
        )
        async def get_customer_transactions(
            customer_id: str,
            limit: Optional[int] = Query(None, ge=1, le=100),
            transaction_type: Optional[str] = Query(None),
        ):
            """Get transaction history for a customer."""
            transactions = service.get_customer_transactions(
                customer_id=customer_id, limit=limit, transaction_type=transaction_type
            )

            return [
                TransactionResponse(
                    id=t.id,
                    customer_id=t.customer_id,
                    transaction_type=t.transaction_type,
                    points=t.points,
                    description=t.description,
                    reference_id=t.reference_id,
                    reward_id=t.reward_id,
                    metadata=t.metadata,
                    created_at=t.created_at,
                )
                for t in transactions
            ]

        @router.get(
            "/customers/{customer_id}/available-rewards",
            response_model=List[RewardResponse],
            summary="Get available rewards for customer",
        )
        async def get_available_rewards(customer_id: str):
            """Get rewards available to a customer."""
            rewards = service.get_available_rewards(customer_id)

            return [
                RewardResponse(
                    id=r.id,
                    name=r.name,
                    description=r.description,
                    reward_type=r.reward_type,
                    points_cost=r.points_cost,
                    value=r.value,
                    is_active=r.is_active,
                    expires_at=r.expires_at,
                    usage_limit=r.usage_limit,
                    used_count=r.used_count,
                    is_available=r.is_available(),
                    is_expired=r.is_expired(),
                    metadata=r.metadata,
                    created_at=r.created_at,
                )
                for r in rewards
            ]

        @router.get(
            "/customers/{customer_id}/tier-progress",
            response_model=TierProgressResponse,
            summary="Get customer tier progress",
        )
        async def get_tier_progress(customer_id: str):
            """Get customer's tier progress information."""
            progress_info = service.calculate_tier_progress(customer_id)

            return TierProgressResponse(**progress_info)

        @router.get(
            "/tiers", response_model=List[TierResponse], summary="Get all program tiers"
        )
        async def get_tiers():
            """Get all tiers in the loyalty program."""
            return [
                TierResponse(
                    id=t.id,
                    name=t.name,
                    description=t.description,
                    points_required=t.points_required,
                    points_multiplier=t.points_multiplier,
                    benefits=t.benefits,
                    is_active=t.is_active,
                    created_at=t.created_at,
                )
                for t in service.program.tiers
                if t.is_active
            ]

        @router.get(
            "/rewards",
            response_model=List[RewardResponse],
            summary="Get all program rewards",
        )
        async def get_rewards():
            """Get all rewards in the loyalty program."""
            return [
                RewardResponse(
                    id=r.id,
                    name=r.name,
                    description=r.description,
                    reward_type=r.reward_type,
                    points_cost=r.points_cost,
                    value=r.value,
                    is_active=r.is_active,
                    expires_at=r.expires_at,
                    usage_limit=r.usage_limit,
                    used_count=r.used_count,
                    is_available=r.is_available(),
                    is_expired=r.is_expired(),
                    metadata=r.metadata,
                    created_at=r.created_at,
                )
                for r in service.program.rewards
                if r.is_active
            ]

        return router

else:

    def create_loyalty_router(*args, **kwargs):
        """Placeholder when FastAPI is not available."""
        raise ImportError("FastAPI is required for create_loyalty_router")
