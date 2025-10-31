"""FastAPI integration example."""

from datetime import datetime, timedelta
from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from loyalty_engine import (
    Customer,
    LoyaltyProgram,
    LoyaltyService,
    Reward,
    RewardType,
    Tier,
    TierBenefit,
)
from loyalty_engine.integrations.fastapi.routers import create_loyalty_router
from loyalty_engine.integrations.fastapi.dependencies import set_loyalty_service


def create_sample_program() -> LoyaltyProgram:
    """Create a sample loyalty program."""
    # Create tiers with benefits
    tiers = [
        Tier(
            name="Bronze",
            description="Entry level tier",
            points_required=0,
            points_multiplier=1.0,
            benefits=[],
        ),
        Tier(
            name="Silver",
            description="Mid-level tier with perks",
            points_required=1000,
            points_multiplier=1.25,
            benefits=[
                TierBenefit(
                    name="Free Standard Shipping",
                    description="Free standard shipping on all orders",
                ),
                TierBenefit(
                    name="Birthday Bonus",
                    description="100 bonus points on birthday",
                    value=100,
                ),
            ],
        ),
        Tier(
            name="Gold",
            description="Premium tier with exclusive benefits",
            points_required=5000,
            points_multiplier=1.5,
            benefits=[
                TierBenefit(
                    name="Free Express Shipping",
                    description="Free express shipping on all orders",
                ),
                TierBenefit(
                    name="Birthday Bonus",
                    description="200 bonus points on birthday",
                    value=200,
                ),
                TierBenefit(
                    name="Priority Support",
                    description="Access to priority customer support",
                ),
            ],
        ),
    ]

    # Create rewards
    rewards = [
        Reward(
            name="$5 Off",
            description="$5 discount on next purchase of $25+",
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
            name="Free Express Shipping",
            description="Free express shipping on next order",
            reward_type=RewardType.FREE_SHIPPING,
            points_cost=300,
        ),
        Reward(
            name="$20 Cash Back",
            description="$20 credited to your account",
            reward_type=RewardType.CASHBACK,
            points_cost=2000,
            value=20.00,
        ),
        Reward(
            name="Limited Edition Mug",
            description="Exclusive branded coffee mug",
            reward_type=RewardType.FREE_PRODUCT,
            points_cost=800,
            usage_limit=50,
        ),
        Reward(
            name="VIP Sale Preview",
            description="24-hour early access to sales",
            reward_type=RewardType.CUSTOM,
            points_cost=1500,
            expires_at=datetime.now() + timedelta(days=30),
            metadata={"access_type": "early_sale", "hours_early": 24},
        ),
    ]

    return LoyaltyProgram(
        name="FastAPI Rewards",
        description="API-powered loyalty program",
        points_per_dollar=1.0,
        points_expiry_months=18,
        tier_reset_period="yearly",
        tiers=tiers,
        rewards=rewards,
    )


def create_app() -> FastAPI:
    """Create FastAPI application with loyalty integration."""
    app = FastAPI(
        title="Loyalty Program API",
        description="A comprehensive loyalty program API built with FastAPI",
        version="1.0.0",
    )

    # Create and set up loyalty service
    program = create_sample_program()
    service = LoyaltyService(program)
    set_loyalty_service(service)

    # Add loyalty router
    loyalty_router = create_loyalty_router(service)
    app.include_router(loyalty_router, prefix="/api/v1")

    # Add custom endpoints
    @app.get("/")
    async def root():
        """Root endpoint with API information."""
        return {
            "message": "Welcome to the Loyalty Program API",
            "program": {
                "name": program.name,
                "tiers": len(program.tiers),
                "rewards": len(program.rewards),
                "points_per_dollar": program.points_per_dollar,
            },
            "docs": "/docs",
            "loyalty_api": "/api/v1/loyalty",
        }

    @app.get("/api/v1/program/info")
    async def get_program_info():
        """Get loyalty program information."""
        return {
            "id": program.id,
            "name": program.name,
            "description": program.description,
            "points_per_dollar": program.points_per_dollar,
            "points_expiry_months": program.points_expiry_months,
            "tier_count": len(program.tiers),
            "reward_count": len(program.rewards),
            "tiers": [
                {
                    "name": tier.name,
                    "points_required": tier.points_required,
                    "multiplier": tier.points_multiplier,
                    "benefits_count": len(tier.benefits),
                }
                for tier in program.tiers
            ],
        }

    @app.get("/api/v1/program/stats")
    async def get_program_stats():
        """Get program statistics."""
        customers = service._customers
        transactions = service._transactions

        total_customers = len(customers)
        active_customers = sum(1 for c in customers.values() if c.is_active)
        total_transactions = len(transactions)

        points_earned = sum(t.points for t in transactions if t.points > 0)
        points_redeemed = abs(sum(t.points for t in transactions if t.points < 0))

        # Tier distribution
        tier_counts = {}
        for customer in customers.values():
            tier = program.get_tier_by_id(customer.current_tier_id)
            tier_name = tier.name if tier else "No Tier"
            tier_counts[tier_name] = tier_counts.get(tier_name, 0) + 1

        # Popular rewards
        reward_redemptions = {}
        for transaction in transactions:
            if transaction.reward_id:
                reward = program.get_reward_by_id(transaction.reward_id)
                if reward:
                    reward_redemptions[reward.name] = (
                        reward_redemptions.get(reward.name, 0) + 1
                    )

        return {
            "customers": {"total": total_customers, "active": active_customers},
            "transactions": {
                "total": total_transactions,
                "points_earned": points_earned,
                "points_redeemed": points_redeemed,
                "net_points": points_earned - points_redeemed,
            },
            "tier_distribution": tier_counts,
            "popular_rewards": dict(
                sorted(reward_redemptions.items(), key=lambda x: x[1], reverse=True)[:5]
            ),
        }

    @app.post("/api/v1/demo/setup")
    async def setup_demo_data():
        """Set up demo customers and transactions."""
        demo_customers = [
            {
                "email": "alice@example.com",
                "external_id": "DEMO001",
                "metadata": {"source": "api_demo", "type": "premium"},
            },
            {
                "email": "bob@example.com",
                "external_id": "DEMO002",
                "metadata": {"source": "api_demo", "type": "standard"},
            },
            {
                "email": "charlie@example.com",
                "external_id": "DEMO003",
                "metadata": {"source": "api_demo", "type": "new"},
            },
        ]

        created_customers = []

        for customer_data in demo_customers:
            customer = Customer(**customer_data)
            service.add_customer(customer)
            created_customers.append(customer)

        # Simulate some activity
        alice, bob, charlie = created_customers

        # Alice's purchases
        service.earn_points_for_purchase(alice.id, 150.0, reference_id="DEMO-001")
        service.earn_points_for_purchase(alice.id, 300.0, reference_id="DEMO-002")
        service.earn_points_for_purchase(alice.id, 500.0, reference_id="DEMO-003")

        # Bob's activity
        service.earn_points_for_purchase(bob.id, 100.0, reference_id="DEMO-004")
        service.earn_points(bob.id, 200, description="Referral bonus")
        service.earn_points_for_purchase(bob.id, 250.0, reference_id="DEMO-005")

        # Charlie's small purchase
        service.earn_points_for_purchase(charlie.id, 50.0, reference_id="DEMO-006")

        # Alice redeems a reward
        available_rewards = service.get_available_rewards(alice.id)
        if available_rewards:
            service.redeem_reward(alice.id, available_rewards[0].id)

        return {
            "message": "Demo data created successfully",
            "customers_created": len(created_customers),
            "customers": [
                {
                    "id": c.id,
                    "email": c.email,
                    "points": c.points.current,
                    "tier": (
                        program.get_tier_by_id(c.current_tier_id).name
                        if c.current_tier_id
                        else "None"
                    ),
                }
                for c in created_customers
            ],
        }

    return app


def run_demo():
    """Run a demonstration of the FastAPI integration."""
    # Create app
    app = create_app()

    return app


# Create the app instance
app = create_app()

if __name__ == "__main__":
    run_demo()
