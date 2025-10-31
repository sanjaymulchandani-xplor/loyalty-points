"""FastAPI dependencies for loyalty engine."""

from typing import Optional

try:
    from fastapi import Depends

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from ...core.models import LoyaltyProgram
from ...core.service import LoyaltyService

if FASTAPI_AVAILABLE:

    # Global service instance - in production, this would be injected
    _loyalty_service: Optional[LoyaltyService] = None

    def set_loyalty_service(service: LoyaltyService) -> None:
        """Set the global loyalty service instance."""
        global _loyalty_service
        _loyalty_service = service

    def get_loyalty_service() -> LoyaltyService:
        """Get the loyalty service dependency."""
        if _loyalty_service is None:
            raise RuntimeError(
                "Loyalty service not initialized. Call set_loyalty_service() first."
            )
        return _loyalty_service

    def create_loyalty_service_from_program(program: LoyaltyProgram) -> LoyaltyService:
        """Create and set a loyalty service from a program."""
        service = LoyaltyService(program)
        set_loyalty_service(service)
        return service

else:

    def set_loyalty_service(*args, **kwargs):
        """Placeholder when FastAPI is not available."""
        raise ImportError("FastAPI is required for loyalty dependencies")

    def get_loyalty_service():
        """Placeholder when FastAPI is not available."""
        raise ImportError("FastAPI is required for loyalty dependencies")

    def create_loyalty_service_from_program(*args, **kwargs):
        """Placeholder when FastAPI is not available."""
        raise ImportError("FastAPI is required for loyalty dependencies")
