"""
Tests for the Address API endpoints.

Uses an in-memory SQLite database so tests are fast, isolated, and do not
touch the development database file.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from main import app

# ---------------------------------------------------------------------------
# Test database setup
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test and drop them after."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SAMPLE_ADDRESS = {
    "street": "1600 Amphitheatre Parkway",
    "city": "Mountain View",
    "state": "California",
    "country": "United States",
    "postal_code": "94043",
    "latitude": 37.4224,
    "longitude": -122.0840,
}


def create_sample_address(overrides: dict | None = None) -> dict:
    payload = {**SAMPLE_ADDRESS, **(overrides or {})}
    response = client.post("/api/v1/addresses/", json=payload)
    assert response.status_code == 201
    return response.json()


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_address_success():
    response = client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)
    assert response.status_code == 201
    data = response.json()
    assert data["street"] == SAMPLE_ADDRESS["street"]
    assert data["city"] == SAMPLE_ADDRESS["city"]
    assert data["latitude"] == SAMPLE_ADDRESS["latitude"]
    assert "id" in data
    assert "created_at" in data


def test_create_address_invalid_latitude():
    payload = {**SAMPLE_ADDRESS, "latitude": 999.0}
    response = client.post("/api/v1/addresses/", json=payload)
    assert response.status_code == 422


def test_create_address_invalid_longitude():
    payload = {**SAMPLE_ADDRESS, "longitude": -999.0}
    response = client.post("/api/v1/addresses/", json=payload)
    assert response.status_code == 422


def test_create_address_missing_required_field():
    payload = {k: v for k, v in SAMPLE_ADDRESS.items() if k != "street"}
    response = client.post("/api/v1/addresses/", json=payload)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def test_get_address_success():
    created = create_sample_address()
    response = client.get(f"/api/v1/addresses/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_address_not_found():
    response = client.get("/api/v1/addresses/999999")
    assert response.status_code == 404


def test_list_addresses():
    create_sample_address()
    create_sample_address({"street": "1 Infinite Loop"})
    response = client.get("/api/v1/addresses/")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_addresses_pagination():
    for i in range(5):
        create_sample_address({"street": f"{i} Test St"})
    response = client.get("/api/v1/addresses/?skip=2&limit=2")
    assert response.status_code == 200
    assert len(response.json()) == 2


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_update_address_partial():
    created = create_sample_address()
    response = client.patch(
        f"/api/v1/addresses/{created['id']}", json={"city": "Sunnyvale"}
    )
    assert response.status_code == 200
    assert response.json()["city"] == "Sunnyvale"
    # Unchanged field should remain the same
    assert response.json()["street"] == SAMPLE_ADDRESS["street"]


def test_update_address_not_found():
    response = client.patch("/api/v1/addresses/999999", json={"city": "Nowhere"})
    assert response.status_code == 404


def test_update_address_invalid_coordinates():
    created = create_sample_address()
    response = client.patch(
        f"/api/v1/addresses/{created['id']}", json={"latitude": 200.0}
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_address_success():
    created = create_sample_address()
    response = client.delete(f"/api/v1/addresses/{created['id']}")
    assert response.status_code == 204

    # Confirm it's gone
    get_response = client.get(f"/api/v1/addresses/{created['id']}")
    assert get_response.status_code == 404


def test_delete_address_not_found():
    response = client.delete("/api/v1/addresses/999999")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Proximity search
# ---------------------------------------------------------------------------


def test_nearby_search_finds_close_address():
    # Googleplex ~37.4224, -122.0840
    create_sample_address()
    # Search from a point ~1 km away
    response = client.get(
        "/api/v1/addresses/nearby/search",
        params={"latitude": 37.4300, "longitude": -122.0840, "distance_km": 5},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_nearby_search_excludes_distant_address():
    # Googleplex in California
    create_sample_address()
    # Search from London — well outside 5 km
    response = client.get(
        "/api/v1/addresses/nearby/search",
        params={"latitude": 51.5074, "longitude": -0.1278, "distance_km": 5},
    )
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_nearby_search_invalid_distance():
    response = client.get(
        "/api/v1/addresses/nearby/search",
        params={"latitude": 37.42, "longitude": -122.08, "distance_km": -1},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
