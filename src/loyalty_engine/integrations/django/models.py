from decimal import Decimal
from typing import Dict, Any

try:
    from django.contrib.auth import get_user_model
    from django.contrib.postgres.fields import JSONField
    from django.core.exceptions import ValidationError
    from django.db import models
    from django.utils import timezone
    from django.utils.translation import gettext_lazy as _

    DJANGO_AVAILABLE = True
except ImportError:
    DJANGO_AVAILABLE = False

if DJANGO_AVAILABLE:
    User = get_user_model()

    class LoyaltyProgramModel(models.Model):
        id = models.CharField(max_length=36, primary_key=True)
        name = models.CharField(max_length=200, unique=True)
        description = models.TextField(blank=True, null=True)
        is_active = models.BooleanField(default=True)
        points_per_dollar = models.DecimalField(
            max_digits=10, decimal_places=2, default=Decimal("1.00")
        )
        points_expiry_months = models.PositiveIntegerField(null=True, blank=True)
        tier_reset_period = models.CharField(
            max_length=20,
            default="yearly",
            choices=[
                ("monthly", "Monthly"),
                ("quarterly", "Quarterly"),
                ("yearly", "Yearly"),
                ("never", "Never"),
            ],
        )
        allow_negative_points = models.BooleanField(default=False)
        metadata = JSONField(default=dict, blank=True)
        created_at = models.DateTimeField(auto_now_add=True)
        updated_at = models.DateTimeField(auto_now=True)

        class Meta:
            db_table = "loyalty_programs"
            verbose_name = _("Loyalty Program")
            verbose_name_plural = _("Loyalty Programs")

        def __str__(self):
            return self.name

    class TierModel(models.Model):
        """Django model for loyalty tiers."""

        id = models.CharField(max_length=36, primary_key=True)
        program = models.ForeignKey(
            LoyaltyProgramModel, on_delete=models.CASCADE, related_name="tiers"
        )
        name = models.CharField(max_length=100)
        description = models.TextField(blank=True, null=True)
        points_required = models.PositiveIntegerField(default=0)
        points_multiplier = models.DecimalField(
            max_digits=5, decimal_places=2, default=Decimal("1.00")
        )
        benefits = JSONField(default=list, blank=True)
        is_active = models.BooleanField(default=True)
        created_at = models.DateTimeField(auto_now_add=True)

        class Meta:
            db_table = "loyalty_tiers"
            verbose_name = _("Loyalty Tier")
            verbose_name_plural = _("Loyalty Tiers")
            ordering = ["points_required"]
            unique_together = [["program", "name"]]

        def __str__(self):
            return f"{self.program.name} - {self.name}"

    class RewardModel(models.Model):
        """Django model for loyalty rewards."""

        REWARD_TYPES = [
            ("discount_percentage", "Discount Percentage"),
            ("discount_fixed", "Fixed Discount"),
            ("free_shipping", "Free Shipping"),
            ("free_product", "Free Product"),
            ("cashback", "Cashback"),
            ("custom", "Custom"),
        ]

        id = models.CharField(max_length=36, primary_key=True)
        program = models.ForeignKey(
            LoyaltyProgramModel, on_delete=models.CASCADE, related_name="rewards"
        )
        name = models.CharField(max_length=200)
        description = models.TextField(blank=True, null=True)
        reward_type = models.CharField(max_length=30, choices=REWARD_TYPES)
        points_cost = models.PositiveIntegerField()
        value = models.TextField(blank=True, null=True)
        is_active = models.BooleanField(default=True)
        expires_at = models.DateTimeField(null=True, blank=True)
        usage_limit = models.PositiveIntegerField(null=True, blank=True)
        used_count = models.PositiveIntegerField(default=0)
        metadata = JSONField(default=dict, blank=True)
        created_at = models.DateTimeField(auto_now_add=True)

        class Meta:
            db_table = "loyalty_rewards"
            verbose_name = _("Loyalty Reward")
            verbose_name_plural = _("Loyalty Rewards")
            ordering = ["points_cost", "name"]

        def __str__(self):
            return f"{self.name} ({self.points_cost} pts)"

        def clean(self):
            if self.expires_at and self.expires_at < timezone.now():
                raise ValidationError(_("Expiry date cannot be in the past"))

        @property
        def is_expired(self):
            return self.expires_at and self.expires_at < timezone.now()

        @property
        def is_available(self):
            if not self.is_active:
                return False
            if self.is_expired:
                return False
            if self.usage_limit and self.used_count >= self.usage_limit:
                return False
            return True

    class CustomerModel(models.Model):
        """Django model for loyalty customers."""

        id = models.CharField(max_length=36, primary_key=True)
        user = models.ForeignKey(
            User,
            on_delete=models.CASCADE,
            related_name="loyalty_customer",
            null=True,
            blank=True,
        )
        program = models.ForeignKey(
            LoyaltyProgramModel, on_delete=models.CASCADE, related_name="customers"
        )
        email = models.EmailField(null=True, blank=True)
        external_id = models.CharField(max_length=100, null=True, blank=True)
        current_points = models.PositiveIntegerField(default=0)
        lifetime_points = models.PositiveIntegerField(default=0)
        pending_points = models.PositiveIntegerField(default=0)
        expired_points = models.PositiveIntegerField(default=0)
        current_tier = models.ForeignKey(
            TierModel,
            on_delete=models.SET_NULL,
            null=True,
            blank=True,
            related_name="customers",
        )
        tier_progress = models.FloatField(default=0.0)
        joined_at = models.DateTimeField(auto_now_add=True)
        last_activity = models.DateTimeField(null=True, blank=True)
        is_active = models.BooleanField(default=True)
        metadata = JSONField(default=dict, blank=True)

        class Meta:
            db_table = "loyalty_customers"
            verbose_name = _("Loyalty Customer")
            verbose_name_plural = _("Loyalty Customers")
            unique_together = [["program", "user"], ["program", "external_id"]]
            indexes = [
                models.Index(fields=["program", "email"]),
                models.Index(fields=["program", "external_id"]),
                models.Index(fields=["current_points"]),
                models.Index(fields=["last_activity"]),
            ]

        def __str__(self):
            identifier = (
                self.user.email if self.user else self.email or self.external_id
            )
            return f"{identifier} ({self.current_points} pts)"

        def update_activity(self):
            """Update last activity timestamp."""
            self.last_activity = timezone.now()
            self.save(update_fields=["last_activity"])

    class TransactionModel(models.Model):
        """Django model for point transactions."""

        TRANSACTION_TYPES = [
            ("earn", "Earn"),
            ("redeem", "Redeem"),
            ("expire", "Expire"),
            ("adjust", "Adjust"),
            ("bonus", "Bonus"),
        ]

        id = models.CharField(max_length=36, primary_key=True)
        customer = models.ForeignKey(
            CustomerModel, on_delete=models.CASCADE, related_name="transactions"
        )
        transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
        points = models.IntegerField()  # Can be negative
        description = models.TextField(blank=True, null=True)
        reference_id = models.CharField(max_length=100, null=True, blank=True)
        reward = models.ForeignKey(
            RewardModel,
            on_delete=models.SET_NULL,
            null=True,
            blank=True,
            related_name="transactions",
        )
        metadata = JSONField(default=dict, blank=True)
        created_at = models.DateTimeField(auto_now_add=True)

        class Meta:
            db_table = "loyalty_transactions"
            verbose_name = _("Loyalty Transaction")
            verbose_name_plural = _("Loyalty Transactions")
            ordering = ["-created_at"]
            indexes = [
                models.Index(fields=["customer", "-created_at"]),
                models.Index(fields=["transaction_type"]),
                models.Index(fields=["reference_id"]),
                models.Index(fields=["created_at"]),
            ]

        def __str__(self):
            return f"{self.customer} - {self.transaction_type} {self.points} pts"

    class RedemptionModel(models.Model):
        """Django model for reward redemptions."""

        STATUS_CHOICES = [
            ("pending", "Pending"),
            ("fulfilled", "Fulfilled"),
            ("cancelled", "Cancelled"),
            ("expired", "Expired"),
        ]

        id = models.CharField(max_length=36, primary_key=True)
        customer = models.ForeignKey(
            CustomerModel, on_delete=models.CASCADE, related_name="redemptions"
        )
        reward = models.ForeignKey(
            RewardModel, on_delete=models.CASCADE, related_name="redemptions"
        )
        transaction = models.OneToOneField(
            TransactionModel, on_delete=models.CASCADE, related_name="redemption"
        )
        status = models.CharField(
            max_length=20, choices=STATUS_CHOICES, default="pending"
        )
        fulfilled_at = models.DateTimeField(null=True, blank=True)
        expires_at = models.DateTimeField(null=True, blank=True)
        metadata = JSONField(default=dict, blank=True)
        created_at = models.DateTimeField(auto_now_add=True)
        updated_at = models.DateTimeField(auto_now=True)

        class Meta:
            db_table = "loyalty_redemptions"
            verbose_name = _("Loyalty Redemption")
            verbose_name_plural = _("Loyalty Redemptions")
            ordering = ["-created_at"]
            indexes = [
                models.Index(fields=["customer", "-created_at"]),
                models.Index(fields=["status"]),
                models.Index(fields=["expires_at"]),
            ]

        def __str__(self):
            return f"{self.customer} - {self.reward.name} ({self.status})"

        @property
        def is_expired(self):
            return self.expires_at and self.expires_at < timezone.now()

else:
    # Fallback classes when Django is not available
    class LoyaltyProgramModel:
        pass

    class TierModel:
        pass

    class RewardModel:
        pass

    class CustomerModel:
        pass

    class TransactionModel:
        pass

    class RedemptionModel:
        pass
