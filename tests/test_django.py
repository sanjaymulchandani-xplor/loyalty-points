import pytest

try:
    import django
    from django.test import TestCase

    DJANGO_AVAILABLE = True
except ImportError:
    DJANGO_AVAILABLE = False


@pytest.mark.skipif(not DJANGO_AVAILABLE, reason="Django not available")
class TestDjangoIntegration:

    def test_django_models_import(self):
        from loyalty_engine.integrations.django.models import (
            CustomerModel,
            LoyaltyProgramModel,
            RewardModel,
            TierModel,
            TransactionModel,
        )

        # Basic import test
        assert CustomerModel is not None
        assert LoyaltyProgramModel is not None
        assert RewardModel is not None
        assert TierModel is not None
        assert TransactionModel is not None

    def test_django_service_import(self):
        from loyalty_engine.integrations.django.service import DjangoLoyaltyService

        assert DjangoLoyaltyService is not None


@pytest.mark.skipif(DJANGO_AVAILABLE, reason="Test for when Django is not available")
class TestDjangoNotAvailable:

    def test_django_service_raises_error(self):
        from loyalty_engine.integrations.django.service import DjangoLoyaltyService

        with pytest.raises(ImportError):
            DjangoLoyaltyService("test_program_id")
