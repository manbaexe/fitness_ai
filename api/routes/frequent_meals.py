"""Frequent meal routes — saved meal templates."""

from fastapi import APIRouter, HTTPException
from api.schemas import SaveFrequentMealRequest, LogFrequentMealRequest
from services.meal_service import (
    save_frequent_meal, get_frequent_meals, log_frequent_meal,
    delete_frequent_meal,
)

router = APIRouter(prefix="/frequent-meals", tags=["frequent-meals"])


@router.post("", status_code=201)
def save_frequent_meal_route(body: SaveFrequentMealRequest):
    """Save a meal as a reusable template."""
    items = [item.model_dump() for item in body.items]
    result = save_frequent_meal(user_id=body.user_id, alias=body.alias, items=items)
    if not result:
        raise HTTPException(status_code=500, detail="Failed to save frequent meal")
    return result


@router.get("")
def get_frequent_meals_route(user_id: str):
    """List all saved frequent meals for a user."""
    return get_frequent_meals(user_id)


@router.post("/{frequent_meal_id}/log", status_code=201)
def log_frequent_meal_route(frequent_meal_id: str, body: LogFrequentMealRequest):
    """Log a saved frequent meal as a new meal entry."""
    meal = log_frequent_meal(
        user_id=body.user_id,
        frequent_meal_id=frequent_meal_id,
        meal_description=body.meal_description,
        meal_type=body.meal_type,
        logged_for=body.logged_for,
    )
    if not meal:
        raise HTTPException(status_code=404, detail="Frequent meal not found")
    return meal


@router.delete("/{frequent_meal_id}")
def delete_frequent_meal_route(frequent_meal_id: str):
    """Delete a saved frequent meal template."""
    result = delete_frequent_meal(frequent_meal_id)
    if not result:
        raise HTTPException(status_code=404, detail="Frequent meal not found")
    return {"status": "deleted", "frequent_meal": result}
