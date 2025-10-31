# Loyalty Engine

[![PyPI version](https://badge.fury.io/py/loyalty-engine.svg)](https://badge.fury.io/py/loyalty-engine)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/sanjaymulchandani-xplor/loyalty-engine/workflows/Tests/badge.svg)](https://github.com/sanjaymulchandani-xplor/loyalty-engine/actions)

A comprehensive Python library for implementing and managing loyalty programs in Django and FastAPI applications. Easily add points, tiers, rewards, and customer engagement features to your applications.

## Features

- **Complete Loyalty System**: Points, tiers, rewards, and customer management
- **Framework Integration**: Native support for Django and FastAPI
- **Flexible Tier System**: Multi-level tiers with benefits and multipliers
- **Rich Rewards**: Multiple reward types (discounts, free shipping, cashback, custom)
- **Transaction Tracking**: Complete audit trail of all loyalty activities
- **Easy Integration**: Simple APIs for quick implementation
- **Well Tested**: Comprehensive test suite with 95%+ coverage
- **Great Documentation**: Detailed guides and API documentation

## Quick Start

### Installation

```bash
# Basic installation
pip install loyalty-engine

# With Django support
pip install loyalty-engine[django]

# With FastAPI support
pip install loyalty-engine[fastapi]

# Install all features
pip install loyalty-engine[all]
```

### Basic Usage

```python
from loyalty_engine import LoyaltyProgram, LoyaltyService, Customer, Tier, Reward

# Create a loyalty program
program = LoyaltyProgram(
    name="My Loyalty Program",
    points_per_dollar=1.0,
    tiers=[
        Tier(name="Bronze", points_required=0, points_multiplier=1.0),
        Tier(name="Silver", points_required=1000, points_multiplier=1.5),
        Tier(name="Gold", points_required=5000, points_multiplier=2.0),
    ],
    rewards=[
        Reward(name="$5 Off", points_cost=500, reward_type="discount_fixed", value=5.00),
        Reward(name="Free Shipping", points_cost=200, reward_type="free_shipping"),
    ]
)

# Initialize the service
service = LoyaltyService(program)

# Create a customer
customer = Customer(email="customer@example.com")
service.add_customer(customer)

# Award points for a purchase
transaction = service.earn_points_for_purchase(
    customer_id=customer.id,
    purchase_amount=50.0,
    description="Online purchase"
)

# Redeem a reward
redemption = service.redeem_reward(
    customer_id=customer.id,
    reward_id=program.rewards[0].id
)

# Check customer status
customer_points = customer.points.current
customer_tier = customer.current_tier_id
```

## Framework Integration

### Django Integration

```python
# settings.py
INSTALLED_APPS = [
    # ... your apps
    'loyalty_engine.integrations.django',
]

# models.py
from loyalty_engine.integrations.django.service import DjangoLoyaltyService

# Create a loyalty service
service = DjangoLoyaltyService(program_id="your-program-id")

# Create customer from Django user
customer = service.get_or_create_customer(
    user=request.user,
    email=request.user.email
)

# Award points
transaction = service.earn_points_for_purchase(
    customer_id=customer.id,
    purchase_amount=order.total
)
```

### FastAPI Integration

```python
from fastapi import FastAPI
from loyalty_engine.integrations.fastapi.routers import create_loyalty_router
from loyalty_engine.integrations.fastapi.dependencies import set_loyalty_service

app = FastAPI()

# Set up loyalty service
service = LoyaltyService(your_program)
set_loyalty_service(service)

# Add loyalty routes
loyalty_router = create_loyalty_router(service)
app.include_router(loyalty_router)

# Now you have these endpoints:
# POST /loyalty/customers - Create customer
# POST /loyalty/points/earn - Award points
# POST /loyalty/rewards/redeem - Redeem reward
# GET /loyalty/customers/{id}/transactions - Get transaction history
# ... and more
```

## Core Concepts

### Points System
- **Current Points**: Available for spending
- **Lifetime Points**: Total earned (used for tier calculation)
- **Pending Points**: Points not yet available
- **Expired Points**: Points that have expired

### Tier System
- Automatic tier progression based on lifetime points
- Configurable point multipliers for each tier
- Custom benefits per tier
- Tier progress tracking

### Rewards System
- Multiple reward types (discounts, free shipping, cashback, custom)
- Flexible pricing in points
- Expiration dates and usage limits
- Automatic availability checking

### Transaction Tracking
- Complete audit trail
- Transaction types: earn, redeem, expire, adjust, bonus
- Reference IDs for external system integration
- Rich metadata support

## Advanced Usage

### Custom Reward Types

```python
# Create a custom reward
custom_reward = Reward(
    name="VIP Event Access",
    reward_type=RewardType.CUSTOM,
    points_cost=10000,
    metadata={
        "event_id": "vip-2024",
        "max_guests": 2,
        "includes_dinner": True
    }
)
```

### Pending Points (for delayed gratification)

```python
# Award pending points (e.g., for returns policy)
transaction = service.earn_points(
    customer_id=customer.id,
    points=500,
    pending=True,
    description="Purchase - pending return period"
)

# Later, release the points
service.release_pending_points(
    customer_id=customer.id,
    amount=500
)
```

### Bulk Operations

```python
# Process multiple transactions
customers = ["customer1", "customer2", "customer3"]
for customer_id in customers:
    service.earn_points(
        customer_id=customer_id,
        points=100,
        description="Holiday bonus"
    )
```

## API Reference

### Core Classes

#### LoyaltyProgram
Main program configuration containing tiers, rewards, and rules.

#### Customer
Represents a customer with points, tier status, and activity history.

#### LoyaltyService
Main service class for all loyalty operations.

#### Points
Points management with current, lifetime, pending, and expired tracking.

#### Tier
Tier definition with requirements, multipliers, and benefits.

#### Reward
Reward definition with type, cost, and availability rules.

### Service Methods

- `add_customer(customer)` - Add a new customer
- `earn_points(customer_id, points)` - Award points
- `earn_points_for_purchase(customer_id, amount)` - Award points for purchase
- `redeem_reward(customer_id, reward_id)` - Redeem a reward
- `adjust_points(customer_id, points, description)` - Manual adjustment
- `get_available_rewards(customer_id)` - Get available rewards
- `get_customer_transactions(customer_id)` - Get transaction history

## Examples

See the [examples](./examples/) directory for complete implementation examples:

- [Basic Usage](./examples/basic_usage.py)
- [Django Integration](./examples/django_example.py)
- [FastAPI Integration](./examples/fastapi_example.py)
- [Advanced Features](./examples/advanced_features.py)

## Testing

```bash
# Install development dependencies
pip install loyalty-engine[dev]

# Run tests
pytest

# Run tests with coverage
pytest --cov=loyalty_engine

# Run specific test categories
pytest -m "not slow"  # Skip slow tests
pytest -m "django"    # Only Django tests
pytest -m "fastapi"   # Only FastAPI tests
```

## Contributing

We welcome contributions! Please see our [Contributing Guide](./CONTRIBUTING.md) for details.

### Development Setup

```bash
# Clone the repository
git clone https://github.com/sanjaymulchandani-xplor/loyalty-engine.git
cd loyalty-engine

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e .[dev]

# Install pre-commit hooks
pre-commit install

# Run tests
pytest
```

## License

This project is licensed under the MIT License - see the [LICENSE](./LICENSE) file for details.

## Changelog

See [CHANGELOG.md](./CHANGELOG.md) for a list of changes.

## Support

- [Documentation](https://loyalty-engine.readthedocs.io/)
- [Issue Tracker](https://github.com/sanjaymulchandani-xplor/loyalty-engine/issues)
- [Discussions](https://github.com/sanjaymulchandani-xplor/loyalty-engine/discussions)

## Roadmap

- [ ] Redis-based session storage
- [ ] GraphQL API support
- [ ] Advanced analytics and reporting
- [ ] Machine learning recommendations
- [ ] Multi-tenant support
- [ ] Loyalty program templates

---

Made with ❤️ by [Sanjay Mulchandani](https://github.com/sanjaymulchandani-xplor)
