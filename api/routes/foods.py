"""Food routes — user's canonical food entries."""

from fastapi import APIRouter
from services.food_service import list_foods

router = APIRouter(prefix="/foods", tags=["foods"])


@router.get("")
def list_foods_route(user_id: str):
    """List all saved foods for a user."""
    return list_foods(user_id)
