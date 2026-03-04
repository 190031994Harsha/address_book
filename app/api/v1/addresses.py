"""
api/v1/addresses.py — HTTP route handlers for the Address resource.

These are deliberately thin. Each handler validates input (Pydantic does
this automatically), calls the service layer, and returns an appropriate
HTTP response. No business logic here.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.session import get_db
from app.schemas.address import AddressCreate, AddressResponse, AddressUpdate
from app.services import address_service

logger = get_logger(__name__)

router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post(
    "/",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new address",
)
def create_address(payload: AddressCreate, db: Session = Depends(get_db)) -> AddressResponse:
    """Create and persist a new address. Coordinates are required."""
    logger.info("POST /addresses")
    return address_service.create_address(db, payload)


@router.get(
    "/",
    response_model=list[AddressResponse],
    summary="List all addresses",
)
def list_addresses(
    skip: int = Query(default=0, ge=0, description="Records to skip (for pagination)"),
    limit: int = Query(default=100, ge=1, le=1000, description="Max records to return"),
    db: Session = Depends(get_db),
) -> list[AddressResponse]:
    """Return all addresses. Use skip/limit for pagination."""
    logger.info("GET /addresses skip=%d limit=%d", skip, limit)
    return address_service.list_addresses(db, skip=skip, limit=limit)


@router.get(
    "/nearby/search",
    response_model=list[AddressResponse],
    summary="Find addresses within a given distance",
)
def find_nearby_addresses(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Origin latitude"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Origin longitude"),
    distance_km: float = Query(..., gt=0, description="Search radius in kilometres"),
    db: Session = Depends(get_db),
) -> list[AddressResponse]:
    """
    Return addresses within distance_km of the supplied coordinates.
    Distance is calculated using geopy's geodesic algorithm (more accurate
    than a basic Haversine formula).
    """
    logger.info("GET /addresses/nearby/search lat=%s lon=%s radius=%s km", latitude, longitude, distance_km)
    return address_service.find_nearby_addresses(db, latitude, longitude, distance_km)


@router.get(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Get a single address by ID",
)
def get_address(address_id: int, db: Session = Depends(get_db)) -> AddressResponse:
    """Fetch one address. Returns 404 if not found."""
    logger.info("GET /addresses/%d", address_id)
    address = address_service.get_address(db, address_id)
    if address is None:
        logger.warning("Address id=%d not found", address_id)
        raise HTTPException(status_code=404, detail=f"Address {address_id} not found.")
    return address


@router.patch(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Partially update an address",
)
def update_address(
    address_id: int,
    payload: AddressUpdate,
    db: Session = Depends(get_db),
) -> AddressResponse:
    """Update only the fields you send — everything else stays the same."""
    logger.info("PATCH /addresses/%d", address_id)
    address = address_service.update_address(db, address_id, payload)
    if address is None:
        raise HTTPException(status_code=404, detail=f"Address {address_id} not found.")
    return address


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an address",
)
def delete_address(address_id: int, db: Session = Depends(get_db)) -> None:
    """Permanently delete an address. Returns 204 on success, 404 if missing."""
    logger.info("DELETE /addresses/%d", address_id)
    deleted = address_service.delete_address(db, address_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Address {address_id} not found.")
