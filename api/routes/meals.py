"""Meal routes — logging, updating, deleting meals and items."""

from fastapi import APIRouter, HTTPException
from api.schemas import LogMealRequest, UpdateMealRequest, AddItemsRequest
from services.meal_service import (
    log_meal, update_meal, delete_meal, add_items_to_meal,
    delete_meal_item, get_meal, get_meal_history,
)

router = APIRouter(prefix="/meals", tags=["meals"])


@router.post("", status_code=201)
def log_meal_route(body: LogMealRequest):
    """Log a new meal with items."""
    items = [item.model_dump() for item in body.items]
    meal = log_meal(
        user_id=body.user_id,
        meal_description=body.meal_description,
        items=items,
        meal_type=body.meal_type,
        logged_for=body.logged_for,
    )
    if not meal:
        raise HTTPException(status_code=500, detail="Failed to log meal")
    return meal


@router.get("")
def get_meals_route(user_id: str, days: int = 7):
    """Fetch meal history for the last N days."""
    return get_meal_history(user_id, days=days)


@router.get("/{meal_id}")
def get_meal_route(meal_id: str):
    """Fetch a single meal with its items."""
    meal = get_meal(meal_id)
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")
    return meal


@router.patch("/{meal_id}")
def update_meal_route(meal_id: str, body: UpdateMealRequest):
    """Update a meal's description, type, or timestamp."""
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    try:
        meal = update_meal(meal_id, **updates)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")
    return meal


@router.delete("/{meal_id}")
def delete_meal_route(meal_id: str):
    """Delete a meal and all its items."""
    meal = delete_meal(meal_id)
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")
    return {"status": "deleted", "meal": meal}


@router.post("/{meal_id}/items", status_code=201)
def add_items_route(meal_id: str, body: AddItemsRequest):
    """Add items to an existing meal."""
    items = [item.model_dump() for item in body.items]
    result = add_items_to_meal(meal_id, items, user_id=body.user_id)
    if not result:
        raise HTTPException(status_code=500, detail="Failed to add items")
    return result


@router.delete("/{meal_id}/items/{item_id}")
def delete_item_route(meal_id: str, item_id: str):
    """Delete a single item from a meal."""
    result = delete_meal_item(item_id)
    if not result:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"status": "deleted", "item": result}
