from datetime import datetime, timedelta

from loyalty_engine import (
    Customer,
    LoyaltyProgram,
    LoyaltyService,
    Points,
    Reward,
    RewardType,
    Tier,
    TierBenefit,
)


def main():

    # Create tier benefits
    silver_benefits = [
        TierBenefit(
            name="Free Standard Shipping",
            description="Free standard shipping on all orders",
        ),
        TierBenefit(
            name="Birthday Bonus",
            description="100 bonus points on your birthday",
            value=100,
        ),
    ]

    gold_benefits = silver_benefits + [
        TierBenefit(
            name="Priority Support", description="Access to priority customer support"
        ),
        TierBenefit(
            name="Early Access", description="Early access to sales and new products"
        ),
    ]

    # Create loyalty program tiers
    tiers = [
        Tier(
            name="Bronze",
            description="Welcome tier for new customers",
            points_required=0,
            points_multiplier=1.0,
            benefits=[],
        ),
        Tier(
            name="Silver",
            description="Mid-level tier with great benefits",
            points_required=1000,
            points_multiplier=1.25,
            benefits=silver_benefits,
        ),
        Tier(
            name="Gold",
            description="Premium tier with exclusive benefits",
            points_required=5000,
            points_multiplier=1.5,
            benefits=gold_benefits,
        ),
        Tier(
            name="Platinum",
            description="Elite tier for our best customers",
            points_required=15000,
            points_multiplier=2.0,
            benefits=gold_benefits
            + [
                TierBenefit(
                    name="Concierge Service",
                    description="Personal shopping concierge service",
                )
            ],
        ),
    ]

    # Create rewards
    rewards = [
        Reward(
            name="$5 Off Next Purchase",
            description="Get $5 off your next purchase of $25 or more",
            reward_type=RewardType.DISCOUNT_FIXED,
            points_cost=500,
            value=5.00,
        ),
        Reward(
            name="10% Off Next Purchase",
            description="Get 10% off your next purchase",
            reward_type=RewardType.DISCOUNT_PERCENTAGE,
            points_cost=1000,
            value=10.0,
        ),
        Reward(
            name="Free Express Shipping",
            description="Free express shipping on your next order",
            reward_type=RewardType.FREE_SHIPPING,
            points_cost=300,
        ),
        Reward(
            name="$25 Cash Back",
            description="$25 credited to your account",
            reward_type=RewardType.CASHBACK,
            points_cost=2500,
            value=25.00,
        ),
        Reward(
            name="Limited Edition T-Shirt",
            description="Exclusive limited edition branded t-shirt",
            reward_type=RewardType.FREE_PRODUCT,
            points_cost=1500,
            usage_limit=100,  # Limited quantity
        ),
        Reward(
            name="Early Black Friday Access",
            description="24-hour early access to Black Friday deals",
            reward_type=RewardType.CUSTOM,
            points_cost=2000,
            expires_at=datetime.now() + timedelta(days=60),
            metadata={
                "access_type": "early_sale",
                "sale_event": "black_friday_2024",
                "hours_early": 24,
            },
        ),
    ]

    # Create loyalty program
    program = LoyaltyProgram(
        name="SuperStore Rewards",
        description="Earn points on every purchase and unlock amazing rewards!",
        points_per_dollar=1.0,
        points_expiry_months=24,  # Points expire after 2 years
        tier_reset_period="yearly",
        allow_negative_points=False,
        tiers=tiers,
        rewards=rewards,
    )

    # Initialize loyalty service
    service = LoyaltyService(program)

    # Create customers
    customers = [
        Customer(
            email="alice@example.com",
            external_id="CUST001",
            metadata={"signup_source": "website", "preferred_contact": "email"},
        ),
        Customer(
            email="bob@example.com",
            external_id="CUST002",
            metadata={"signup_source": "mobile_app", "preferred_contact": "sms"},
        ),
        Customer(email="charlie@example.com", external_id="CUST003"),
    ]

    # Add customers to program
    for customer in customers:
        service.add_customer(customer)

    # Simulate customer activity
    alice = customers[0]
    bob = customers[1]
    charlie = customers[2]

    # Alice makes several purchases
    # Purchase 1: $75 order
    transaction = service.earn_points_for_purchase(
        customer_id=alice.id,
        purchase_amount=75.0,
        description="Online order #1001",
        reference_id="ORDER-1001",
    )

    # Purchase 2: $150 order
    transaction = service.earn_points_for_purchase(
        customer_id=alice.id,
        purchase_amount=150.0,
        description="Online order #1002",
        reference_id="ORDER-1002",
    )

    # Check tier upgrade
    alice = service.get_customer(alice.id)
    current_tier = service.program.get_tier_by_id(alice.current_tier_id)

    # Purchase 3: $200 order (with Silver tier multiplier)
    transaction = service.earn_points_for_purchase(
        customer_id=alice.id,
        purchase_amount=200.0,
        description="Online order #1003",
        reference_id="ORDER-1003",
    )

    # Check Alice's tier progress
    progress = service.calculate_tier_progress(alice.id)

    # Bob's activity
    # Multiple smaller purchases
    purchases = [50.0, 25.0, 100.0, 75.0]
    for i, amount in enumerate(purchases, 1):
        transaction = service.earn_points_for_purchase(
            customer_id=bob.id,
            purchase_amount=amount,
            description=f"Purchase #{i}",
            reference_id=f"BOB-{i:03d}",
        )

    # Give Bob a bonus
    service.earn_points(
        customer_id=bob.id,
        points=500,
        description="Welcome bonus for mobile app signup",
    )

    # Show available rewards for customers
    for customer in [alice, bob]:
        customer_obj = service.get_customer(customer.id)
        available_rewards = service.get_available_rewards(customer.id)

    # Alice redeems a reward
    alice_obj = service.get_customer(alice.id)
    available_rewards = service.get_available_rewards(alice.id)

    if available_rewards:
        reward_to_redeem = available_rewards[0]  # Redeem first available reward

        points_before = alice_obj.points.current
        transaction = service.redeem_reward(
            customer_id=alice.id, reward_id=reward_to_redeem.id
        )

        alice_obj = service.get_customer(alice.id)  # Refresh

    # Show transaction history
    for customer in [alice, bob]:
        customer_obj = service.get_customer(customer.id)
        transactions = service.get_customer_transactions(customer.id, limit=5)

    # Program statistics
    total_customers = len(service._customers)
    total_transactions = len(service._transactions)
    total_points_issued = sum(
        txn.points for txn in service._transactions if txn.points > 0
    )
    total_points_redeemed = abs(
        sum(txn.points for txn in service._transactions if txn.points < 0)
    )

    # Tier distribution
    tier_counts = {}
    for customer_id, customer in service._customers.items():
        tier = service.program.get_tier_by_id(customer.current_tier_id)
        tier_name = tier.name if tier else "No Tier"
        tier_counts[tier_name] = tier_counts.get(tier_name, 0) + 1


if __name__ == "__main__":
    main()
