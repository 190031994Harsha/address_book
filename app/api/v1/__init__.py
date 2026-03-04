"""API v1 — aggregates all resource routers."""

from fastapi import APIRouter

from app.api.v1 import addresses

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(addresses.router)
