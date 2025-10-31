"""Django service layer for loyalty engine."""

from typing import Dict, List, Optional, Union
from uuid import uuid4

try:
    from django.db import transaction
    from django.utils import timezone

    DJANGO_AVAILABLE = True
except ImportError:
    DJANGO_AVAILABLE = False

from ...core.exceptions import (
    CustomerNotFoundError,
    DuplicateTransactionError,
    InsufficientPointsError,
    InvalidRewardError,
)
from ...core.models import TransactionType

if DJANGO_AVAILABLE:
    from .models import (
        CustomerModel,
        LoyaltyProgramModel,
        RedemptionModel,
        RewardModel,
        TierModel,
        TransactionModel,
    )

    class DjangoLoyaltyService:
        """Django-specific loyalty service."""

        def __init__(self, program_id: str):
            """Initialize with a loyalty program ID."""
            try:
                self.program = LoyaltyProgramModel.objects.get(
                    id=program_id, is_active=True
                )
            except LoyaltyProgramModel.DoesNotExist:
                raise ValueError(f"Loyalty program {program_id} not found")

        @transaction.atomic
        def get_or_create_customer(
            self,
            user=None,
            email: Optional[str] = None,
            external_id: Optional[str] = None,
            metadata: Optional[Dict] = None,
        ) -> CustomerModel:
            """Get or create a customer in the loyalty program."""
            if not user and not email and not external_id:
                raise ValueError("Must provide user, email, or external_id")

            # Try to find existing customer
            customer = None
            if user:
                try:
                    customer = CustomerModel.objects.get(
                        program=self.program, user=user
                    )
                except CustomerModel.DoesNotExist:
                    pass

            if not customer and external_id:
                try:
                    customer = CustomerModel.objects.get(
                        program=self.program, external_id=external_id
                    )
                except CustomerModel.DoesNotExist:
                    pass

            if not customer and email:
                try:
                    customer = CustomerModel.objects.get(
                        program=self.program, email=email
                    )
                except CustomerModel.DoesNotExist:
                    pass

            # Create new customer if not found
            if not customer:
                customer = CustomerModel.objects.create(
                    id=str(uuid4()),
                    program=self.program,
                    user=user,
                    email=email,
                    external_id=external_id,
                    metadata=metadata or {},
                )
                self._update_customer_tier(customer)

            return customer

        def get_customer(self, customer_id: str) -> CustomerModel:
            """Get customer by ID."""
            try:
                return CustomerModel.objects.get(id=customer_id, program=self.program)
            except CustomerModel.DoesNotExist:
                raise CustomerNotFoundError(customer_id)

        @transaction.atomic
        def earn_points(
            self,
            customer_id: str,
            points: int,
            description: Optional[str] = None,
            reference_id: Optional[str] = None,
            transaction_id: Optional[str] = None,
            pending: bool = False,
        ) -> TransactionModel:
            """Award points to a customer."""
            customer = self.get_customer(customer_id)

            # Create transaction
            transaction_obj = TransactionModel(
                id=transaction_id or str(uuid4()),
                customer=customer,
                transaction_type=TransactionType.EARN.value,
                points=points,
                description=description or f"Earned {points} points",
                reference_id=reference_id,
            )

            # Check for duplicate
            if TransactionModel.objects.filter(id=transaction_obj.id).exists():
                raise DuplicateTransactionError(transaction_obj.id)

            # Update customer points
            if pending:
                customer.pending_points += points
            else:
                customer.current_points += points
                customer.lifetime_points += points

                # Check for tier upgrade
                old_tier = customer.current_tier
                self._update_customer_tier(customer)

                if customer.current_tier != old_tier:
                    transaction_obj.metadata["tier_upgrade"] = {
                        "old_tier": old_tier.name if old_tier else None,
                        "new_tier": (
                            customer.current_tier.name
                            if customer.current_tier
                            else None
                        ),
                    }

            customer.update_activity()
            customer.save()
            transaction_obj.save()

            return transaction_obj

        @transaction.atomic
        def earn_points_for_purchase(
            self,
            customer_id: str,
            purchase_amount: float,
            description: Optional[str] = None,
            reference_id: Optional[str] = None,
            transaction_id: Optional[str] = None,
        ) -> TransactionModel:
            """Award points based on purchase amount."""
            customer = self.get_customer(customer_id)
            points = int(purchase_amount * float(self.program.points_per_dollar))

            # Apply tier multiplier
            if customer.current_tier:
                points = int(points * float(customer.current_tier.points_multiplier))

            return self.earn_points(
                customer_id=customer_id,
                points=points,
                description=description or f"Purchase of ${purchase_amount:.2f}",
                reference_id=reference_id,
                transaction_id=transaction_id,
            )

        @transaction.atomic
        def redeem_reward(
            self,
            customer_id: str,
            reward_id: str,
            transaction_id: Optional[str] = None,
        ) -> TransactionModel:
            """Redeem a reward for a customer."""
            customer = self.get_customer(customer_id)

            try:
                reward = RewardModel.objects.get(
                    id=reward_id, program=self.program, is_active=True
                )
            except RewardModel.DoesNotExist:
                raise InvalidRewardError(reward_id)

            if not reward.is_available:
                raise InvalidRewardError(reward_id, "Reward is not available")

            if customer.current_points < reward.points_cost:
                raise InsufficientPointsError(
                    reward.points_cost, customer.current_points
                )

            # Create transaction
            transaction_obj = TransactionModel(
                id=transaction_id or str(uuid4()),
                customer=customer,
                transaction_type=TransactionType.REDEEM.value,
                points=-reward.points_cost,
                description=f"Redeemed reward: {reward.name}",
                reward=reward,
            )

            # Check for duplicate
            if TransactionModel.objects.filter(id=transaction_obj.id).exists():
                raise DuplicateTransactionError(transaction_obj.id)

            # Update customer points and reward usage
            customer.current_points -= reward.points_cost
            reward.used_count += 1

            customer.update_activity()
            customer.save()
            reward.save()
            transaction_obj.save()

            # Create redemption record
            redemption = RedemptionModel.objects.create(
                id=str(uuid4()),
                customer=customer,
                reward=reward,
                transaction=transaction_obj,
                status="pending",
            )

            return transaction_obj

        @transaction.atomic
        def adjust_points(
            self,
            customer_id: str,
            points: int,
            description: str,
            reference_id: Optional[str] = None,
            transaction_id: Optional[str] = None,
        ) -> TransactionModel:
            """Manually adjust customer points."""
            customer = self.get_customer(customer_id)

            # Check negative balance
            if points < 0 and not self.program.allow_negative_points:
                if customer.current_points + points < 0:
                    raise InsufficientPointsError(abs(points), customer.current_points)

            # Create transaction
            transaction_obj = TransactionModel(
                id=transaction_id or str(uuid4()),
                customer=customer,
                transaction_type=TransactionType.ADJUST.value,
                points=points,
                description=description,
                reference_id=reference_id,
            )

            # Check for duplicate
            if TransactionModel.objects.filter(id=transaction_obj.id).exists():
                raise DuplicateTransactionError(transaction_obj.id)

            # Update customer points
            if points > 0:
                customer.current_points += points
                customer.lifetime_points += points
                self._update_customer_tier(customer)
            else:
                customer.current_points += points  # points is negative

            customer.update_activity()
            customer.save()
            transaction_obj.save()

            return transaction_obj

        @transaction.atomic
        def release_pending_points(
            self,
            customer_id: str,
            amount: Optional[int] = None,
            description: Optional[str] = None,
            transaction_id: Optional[str] = None,
        ) -> TransactionModel:
            """Release pending points to available points."""
            customer = self.get_customer(customer_id)

            if amount is None:
                amount = customer.pending_points
            else:
                amount = min(amount, customer.pending_points)

            if amount == 0:
                raise ValueError("No pending points to release")

            # Create transaction
            transaction_obj = TransactionModel(
                id=transaction_id or str(uuid4()),
                customer=customer,
                transaction_type=TransactionType.EARN.value,
                points=amount,
                description=description or f"Released {amount} pending points",
            )

            # Update customer points
            customer.pending_points -= amount
            customer.current_points += amount
            customer.lifetime_points += amount

            self._update_customer_tier(customer)
            customer.update_activity()
            customer.save()
            transaction_obj.save()

            return transaction_obj

        def get_customer_transactions(
            self,
            customer_id: str,
            limit: Optional[int] = None,
            transaction_type: Optional[str] = None,
        ) -> List[TransactionModel]:
            """Get transactions for a customer."""
            customer = self.get_customer(customer_id)

            queryset = TransactionModel.objects.filter(customer=customer)

            if transaction_type:
                queryset = queryset.filter(transaction_type=transaction_type)

            queryset = queryset.order_by("-created_at")

            if limit:
                queryset = queryset[:limit]

            return list(queryset)

        def get_available_rewards(self, customer_id: str) -> List[RewardModel]:
            """Get rewards available to a customer."""
            customer = self.get_customer(customer_id)

            return list(
                RewardModel.objects.filter(
                    program=self.program,
                    is_active=True,
                    points_cost__lte=customer.current_points,
                )
                .exclude(expires_at__lt=timezone.now())
                .filter(
                    models.Q(usage_limit__isnull=True)
                    | models.Q(used_count__lt=models.F("usage_limit"))
                )
            )

        def get_customer_tier_benefits(self, customer_id: str) -> List[str]:
            """Get current tier benefits for a customer."""
            customer = self.get_customer(customer_id)

            if not customer.current_tier:
                return []

            return [
                benefit.get("name", "") for benefit in customer.current_tier.benefits
            ]

        def _update_customer_tier(self, customer: CustomerModel) -> None:
            """Update customer's tier based on lifetime points."""
            eligible_tier = (
                TierModel.objects.filter(
                    program=self.program,
                    is_active=True,
                    points_required__lte=customer.lifetime_points,
                )
                .order_by("-points_required")
                .first()
            )

            if eligible_tier:
                customer.current_tier = eligible_tier

                # Calculate progress to next tier
                next_tier = (
                    TierModel.objects.filter(
                        program=self.program,
                        is_active=True,
                        points_required__gt=eligible_tier.points_required,
                    )
                    .order_by("points_required")
                    .first()
                )

                if next_tier:
                    points_needed = next_tier.points_required - customer.lifetime_points
                    total_gap = (
                        next_tier.points_required - eligible_tier.points_required
                    )
                    customer.tier_progress = max(0, 1 - (points_needed / total_gap))
                else:
                    customer.tier_progress = 1.0

else:

    class DjangoLoyaltyService:
        """Placeholder when Django is not available."""

        def __init__(self, *args, **kwargs):
            raise ImportError("Django is required for DjangoLoyaltyService")
