"""
Loyalty Engine - A comprehensive Python library for implementing and managing loyalty programs.

This package provides tools for creating loyalty programs in Django and FastAPI applications,
including points management, tier systems, rewards, and customer engagement features.
"""

__version__ = "0.1.0"
__author__ = "Sanjay Mulchandani"
__email__ = "your.email@example.com"

from .core.exceptions import LoyaltyEngineError
from .core.models import Customer, LoyaltyProgram, Points, Reward, Tier, Transaction

__all__ = [
    "Customer",
    "LoyaltyProgram",
    "Points",
    "Reward",
    "Tier",
    "Transaction",
    "LoyaltyEngineError",
]
