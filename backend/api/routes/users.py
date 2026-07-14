"""User routes — profile creation & management."""

from fastapi import APIRouter, HTTPException
from api.schemas import CreateUserRequest, UpdateUserRequest
from services.user_service import (
    create_user, get_user_by_id, get_user_by_name, get_user_by_auth_id,
    update_user_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", status_code=201)
def create_user_route(body: CreateUserRequest):
    """Onboard a new user with body stats. Returns profile with calculated TDEE & macros."""
    existing = get_user_by_name(body.name)
    if existing:
        raise HTTPException(status_code=409, detail="User with that name already exists")

    user = create_user(
        name=body.name,
        age=body.age,
        weight_kg=body.weight_kg,
        height_cm=body.height_cm,
        activity_level=body.activity_level,
        goal=body.goal,
        auth_id=body.auth_id,
    )
    if not user:
        raise HTTPException(status_code=500, detail="Failed to create user")
    return user


@router.get("/by-auth/{auth_id}")
def get_user_by_auth_route(auth_id: str):
    """Fetch a user by their Supabase auth ID (for web app login flow)."""
    user = get_user_by_auth_id(auth_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/{user_id}")
def get_user_route(user_id: str):
    """Fetch a user profile by ID."""
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}")
def update_user_route(user_id: str, body: UpdateUserRequest):
    """Update user profile fields. Recalculates TDEE/macros if body stats change."""
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    user = update_user_profile(user_id, updates)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
