"""Food service — canonical food entries for normalization."""

from db.client import query, insert, update


def get_or_create_food(user_id: str, name: str, calories: float,
                       protein_g: float, carbs_g: float, fat_g: float,
                       quantity: float = None, unit: str = None) -> dict:
    """Look up a food by name (case-insensitive). If it exists, return it.
    If not, create it with the given macros as defaults. Returns the food row."""

    existing = get_food_by_name(user_id, name)
    if existing:
        return existing

    data = {
        "user_id": user_id,
        "name": name.strip().lower(),
        "default_quantity": quantity,
        "default_unit": unit,
        "calories_per_serving": calories,
        "protein_per_serving": protein_g,
        "carbs_per_serving": carbs_g,
        "fat_per_serving": fat_g,
    }
    result = insert("foods", data)
    return result[0] if result else None


def get_food_by_name(user_id: str, name: str) -> dict | None:
    """Find a food by name (case-insensitive) for a given user."""
    result = query("foods", {
        "user_id": f"eq.{user_id}",
        "name": f"ilike.{name.strip()}",
    })
    return result[0] if result else None


def list_foods(user_id: str) -> list:
    """List all saved foods for a user, alphabetically."""
    return query("foods", {
        "user_id": f"eq.{user_id}",
        "order": "name.asc",
    })


def update_food(food_id: str, updates: dict) -> dict | None:
    """Update a food's default macros or name."""
    result = update("foods", {"id": f"eq.{food_id}"}, updates)
    return result[0] if result else None
