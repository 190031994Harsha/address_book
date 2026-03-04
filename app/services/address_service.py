"""
services/address_service.py — all database + business logic lives here.

Route handlers call these functions. Nothing in this file knows about
HTTP — that separation makes it easy to test and to reuse from other
contexts (CLI scripts, background tasks, etc.).
"""

from geopy.distance import geodesic
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.address import Address
from app.schemas.address import AddressCreate, AddressUpdate

logger = get_logger(__name__)


def create_address(db: Session, payload: AddressCreate) -> Address:
    logger.info(
        "Creating address: street=%r city=%r lat=%s lon=%s",
        payload.street, payload.city, payload.latitude, payload.longitude,
    )
    address = Address(**payload.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)
    logger.info("Address created with id=%d", address.id)
    return address


def get_address(db: Session, address_id: int) -> Address | None:
    logger.debug("Fetching address id=%d", address_id)
    return db.get(Address, address_id)


def list_addresses(db: Session, skip: int = 0, limit: int = 100) -> list[Address]:
    logger.debug("Listing addresses skip=%d limit=%d", skip, limit)
    return db.query(Address).offset(skip).limit(limit).all()


def update_address(db: Session, address_id: int, payload: AddressUpdate) -> Address | None:
    """Apply only the fields that were actually sent in the request body."""
    address = db.get(Address, address_id)
    if address is None:
        logger.warning("Update failed — id=%d not found", address_id)
        return None

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(address, field, value)

    db.commit()
    db.refresh(address)
    logger.info("Address id=%d updated fields=%s", address_id, list(update_data.keys()))
    return address


def delete_address(db: Session, address_id: int) -> bool:
    """Returns True if deleted, False if the record didn't exist."""
    address = db.get(Address, address_id)
    if address is None:
        logger.warning("Delete failed — id=%d not found", address_id)
        return False

    db.delete(address)
    db.commit()
    logger.info("Address id=%d deleted", address_id)
    return True


def find_nearby_addresses(
    db: Session,
    latitude: float,
    longitude: float,
    distance_km: float,
) -> list[Address]:
    """
    Return addresses within distance_km of the given point.

    We use geopy's geodesic distance, which accounts for the Earth's
    ellipsoidal shape. It's more accurate than a Haversine formula and
    avoids maintaining hand-rolled math that could silently have bugs.

    For very large datasets a bounding-box pre-filter on the SQL side
    would reduce Python-side work, but for this scale it's fine as-is.
    """
    logger.info(
        "Proximity search: lat=%s lon=%s radius=%s km", latitude, longitude, distance_km
    )
    origin = (latitude, longitude)
    all_addresses = db.query(Address).all()

    nearby = [
        addr for addr in all_addresses
        if geodesic(origin, (addr.latitude, addr.longitude)).kilometers <= distance_km
    ]

    logger.info("Found %d address(es) within %s km", len(nearby), distance_km)
    return nearby
