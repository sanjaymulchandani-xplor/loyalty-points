import os
import django
from django.conf import settings

# Configure Django settings
if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": ":memory:",
            }
        },
        INSTALLED_APPS=[
            "django.contrib.auth",
            "django.contrib.contenttypes",
            "loyalty_engine.integrations.django",
        ],
        SECRET_KEY="demo-secret-key-not-for-production",
        USE_TZ=True,
    )
    django.setup()

from django.contrib.auth.models import User
from django.db import transaction
from loyalty_engine.integrations.django.models import (
    CustomerModel,
    LoyaltyProgramModel,
    RewardModel,
    TierModel,
    TransactionModel,
)
from loyalty_engine.integrations.django.service import DjangoLoyaltyService


def setup_program():
    """Set up a sample loyalty program in Django."""
    # Create loyalty program
    program = LoyaltyProgramModel.objects.create(
        id="superstore-rewards",
        name="SuperStore Django Rewards",
        description="Django-powered loyalty program",
        points_per_dollar=1.0,
        points_expiry_months=12,
        tier_reset_period="yearly",
    )

    # Create tiers
    bronze = TierModel.objects.create(
        id="bronze-tier",
        program=program,
        name="Bronze",
        description="Entry level",
        points_required=0,
        points_multiplier=1.0,
        benefits=[],
    )

    silver = TierModel.objects.create(
        id="silver-tier",
        program=program,
        name="Silver",
        description="Mid level with benefits",
        points_required=1000,
        points_multiplier=1.25,
        benefits=[
            {"name": "Free Shipping", "description": "Free standard shipping"},
            {"name": "Birthday Bonus", "description": "100 bonus points", "value": 100},
        ],
    )

    gold = TierModel.objects.create(
        id="gold-tier",
        program=program,
        name="Gold",
        description="Premium tier",
        points_required=5000,
        points_multiplier=1.5,
        benefits=[
            {"name": "Free Shipping", "description": "Free standard shipping"},
            {"name": "Birthday Bonus", "description": "200 bonus points", "value": 200},
            {"name": "Priority Support", "description": "24/7 priority support"},
        ],
    )

    # Create rewards
    rewards_data = [
        {
            "id": "discount-5",
            "name": "$5 Off",
            "description": "$5 off next purchase",
            "reward_type": "discount_fixed",
            "points_cost": 500,
            "value": "5.00",
        },
        {
            "id": "discount-10pct",
            "name": "10% Off",
            "description": "10% off next purchase",
            "reward_type": "discount_percentage",
            "points_cost": 1000,
            "value": "10",
        },
        {
            "id": "free-shipping",
            "name": "Free Express Shipping",
            "description": "Free express shipping",
            "reward_type": "free_shipping",
            "points_cost": 300,
        },
    ]

    for reward_data in rewards_data:
        RewardModel.objects.create(program=program, **reward_data)

    return program


def main():
    """Demonstrate Django integration."""
    # Create database tables
    from django.core.management import execute_from_command_line

    execute_from_command_line(["manage.py", "migrate", "--run-syncdb"])

    with transaction.atomic():
        # Set up program
        program = setup_program()

        # Initialize service
        service = DjangoLoyaltyService(program.id)

        # Create Django users
        user1 = User.objects.create_user(
            username="alice", email="alice@example.com", password="password123"
        )

        user2 = User.objects.create_user(
            username="bob", email="bob@example.com", password="password123"
        )

        # Create loyalty customers
        alice = service.get_or_create_customer(
            user=user1, metadata={"signup_source": "website"}
        )

        bob = service.get_or_create_customer(
            user=user2, metadata={"signup_source": "mobile_app"}
        )

        # Simulate purchases

        # Alice's purchases
        txn1 = service.earn_points_for_purchase(
            customer_id=alice.id,
            purchase_amount=75.0,
            description="Electronics purchase",
            reference_id="ORDER-1001",
        )

        txn2 = service.earn_points_for_purchase(
            customer_id=alice.id,
            purchase_amount=250.0,
            description="Home goods purchase",
            reference_id="ORDER-1002",
        )

        # Check Alice's tier after purchases
        alice.refresh_from_db()

        # Bob's purchases
        txn3 = service.earn_points_for_purchase(
            customer_id=bob.id,
            purchase_amount=100.0,
            description="Clothing purchase",
            reference_id="ORDER-1003",
        )

        # Award bonus points
        bonus_txn = service.earn_points(
            customer_id=bob.id, points=300, description="Mobile app signup bonus"
        )

        # Show available rewards
        alice_rewards = service.get_available_rewards(alice.id)
        bob_rewards = service.get_available_rewards(bob.id)

        # Redeem a reward
        if alice_rewards:
            reward = alice_rewards[0]
            redemption = service.redeem_reward(
                customer_id=alice.id, reward_id=reward.id
            )

            alice.refresh_from_db()

        # Show transaction history using Django ORM

        alice_transactions = TransactionModel.objects.filter(customer=alice).order_by(
            "-created_at"
        )[:5]

        # Program statistics using Django aggregation
        from django.db.models import Count, Sum

        customer_count = CustomerModel.objects.filter(program=program).count()
        total_transactions = TransactionModel.objects.filter(
            customer__program=program
        ).count()

        points_earned = (
            TransactionModel.objects.filter(
                customer__program=program, points__gt=0
            ).aggregate(total=Sum("points"))["total"]
            or 0
        )

        points_redeemed = abs(
            TransactionModel.objects.filter(
                customer__program=program, points__lt=0
            ).aggregate(total=Sum("points"))["total"]
            or 0
        )

        # Tier distribution
        tier_distribution = (
            CustomerModel.objects.filter(program=program)
            .values("current_tier__name")
            .annotate(count=Count("id"))
        )


if __name__ == "__main__":
    main()
