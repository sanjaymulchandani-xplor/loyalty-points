import pytest

try:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


@pytest.mark.skipif(not FASTAPI_AVAILABLE, reason="FastAPI not available")
class TestFastAPIIntegration:

    def test_fastapi_schemas_import(self):
        """Test that FastAPI schemas can be imported."""
        from loyalty_engine.integrations.fastapi.schemas import (
            CustomerResponse,
            EarnPointsRequest,
            TransactionResponse,
        )

        assert CustomerResponse is not None
        assert EarnPointsRequest is not None
        assert TransactionResponse is not None

    def test_fastapi_router_import(self):
        """Test that FastAPI router can be imported."""
        from loyalty_engine.integrations.fastapi.routers import create_loyalty_router

        assert create_loyalty_router is not None

    @pytest.fixture
    def sample_app(self, loyalty_service):
        """Create a test FastAPI app with loyalty router."""
        from loyalty_engine.integrations.fastapi.routers import create_loyalty_router
        from loyalty_engine.integrations.fastapi.dependencies import set_loyalty_service

        app = FastAPI()
        set_loyalty_service(loyalty_service)
        router = create_loyalty_router(loyalty_service)
        app.include_router(router)

        return app

    @pytest.fixture
    def client(self, sample_app):
        """Create a test client."""
        return TestClient(sample_app)

    def test_create_customer_endpoint(self, client):
        """Test create customer endpoint."""
        response = client.post(
            "/loyalty/customers",
            json={"email": "test@example.com", "external_id": "CUST001"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["external_id"] == "CUST001"
        assert data["current_points"] == 0

    def test_earn_points_endpoint(self, client, sample_customer, loyalty_service):
        """Test earn points endpoint."""
        # First add customer
        loyalty_service.add_customer(sample_customer)

        response = client.post(
            "/loyalty/points/earn",
            json={
                "customer_id": sample_customer.id,
                "points": 500,
                "description": "Test earn",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["points"] == 500
        assert data["customer_id"] == sample_customer.id


@pytest.mark.skipif(FASTAPI_AVAILABLE, reason="Test for when FastAPI is not available")
class TestFastAPINotAvailable:
    """Test behavior when FastAPI is not available."""

    def test_fastapi_router_raises_error(self):
        """Test that FastAPI router raises error when FastAPI not available."""
        from loyalty_engine.integrations.fastapi.routers import create_loyalty_router

        with pytest.raises(ImportError):
            create_loyalty_router(None)
