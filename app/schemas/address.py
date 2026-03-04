"""
schemas/address.py — Pydantic models for request validation and response shaping.

Keeping these separate from the ORM model means we control exactly what
comes in and what goes out, without leaking internal DB details.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Annotated types with built-in bounds — reused across Create and Update
Latitude = Annotated[
    float,
    Field(ge=-90.0, le=90.0, description="Latitude in decimal degrees (-90 to 90)"),
]
Longitude = Annotated[
    float,
    Field(ge=-180.0, le=180.0, description="Longitude in decimal degrees (-180 to 180)"),
]


class AddressCreate(BaseModel):
    """Everything the caller must (or may) send when creating an address."""

    street: str = Field(..., min_length=1, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    country: str = Field(..., min_length=1, max_length=100)
    # postal_code is genuinely optional — not every address has one
    postal_code: str | None = Field(default=None, max_length=20)
    latitude: Latitude
    longitude: Longitude

    @field_validator("street", "city", "state", "country", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        return value.strip()


class AddressUpdate(BaseModel):
    """All fields optional so callers can do partial (PATCH) updates."""

    street: str | None = Field(default=None, min_length=1, max_length=255)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    state: str | None = Field(default=None, min_length=1, max_length=100)
    country: str | None = Field(default=None, min_length=1, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    latitude: Latitude | None = None
    longitude: Longitude | None = None

    @field_validator("street", "city", "state", "country", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else value


class AddressResponse(BaseModel):
    """What the API returns — always includes id and timestamps."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    street: str
    city: str
    state: str
    country: str
    postal_code: str | None
    latitude: float
    longitude: float
    created_at: datetime
    updated_at: datetime


class ProximityQuery(BaseModel):
    """Query params for the nearby-search endpoint."""

    latitude: Latitude
    longitude: Longitude
    distance_km: float = Field(..., gt=0, description="Search radius in kilometres")
