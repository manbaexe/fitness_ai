from db.client import query, insert, update, delete
from services.user_service import get_user_by_id
from services.food_service import get_or_create_food
from datetime import datetime, timedelta, timezone

# Schema (deployed):
#   meals(id, user_id, meal_description NOT NULL, meal_type CHECK in
#         breakfast|lunch|dinner|snack, logged_for timestamptz NOT NULL,
#         created_at, calories_total, protein_total, carbs_total, fat_total)
#   meal_items(id, meal_id, food_name, quantity, unit,
#              calories, protein_g, carbs_g, fat_g)
#   user_frequent_meals(id, user_id, alias, meal_items_json jsonb,
#                       usage_count int default 1, created_at)

VALID_MEAL_TYPES = {"breakfast", "lunch", "dinner", "snack"}


def _now():
    """Current time as UTC ISO string. Simple, no timezone DB needed."""
    return datetime.now(timezone.utc).isoformat()


def _today():
    """Today's date as YYYY-MM-DD (local machine time)."""
    return datetime.now().date()


# ---------- meal logging ----------

def log_meal(user_id: str, meal_description: str, items: list,
             meal_type: str = None, logged_for: str = None):
    """Log a meal with its items. `items` is a list of dicts with keys:
    food_name, quantity, unit, calories, protein_g, carbs_g, fat_g.
    Totals are computed from items and stored on the meal row.
    `logged_for` is an ISO-8601 timestamp; defaults to now (UTC)."""

    if not logged_for:
        logged_for = _now()

    if meal_type and meal_type not in VALID_MEAL_TYPES:
        raise ValueError(
            f"meal_type must be one of {sorted(VALID_MEAL_TYPES)}, got {meal_type!r}")

    cleaned_items = [_clean_item(it, user_id) for it in items]
    totals = _sum_items(cleaned_items)

    meal_data = {
        "user_id": user_id,
        "meal_description": meal_description,
        "meal_type": meal_type,
        "logged_for": logged_for,
        "calories_total": totals["calories"],
        "protein_total": totals["protein_g"],
        "carbs_total": totals["carbs_g"],
        "fat_total": totals["fat_g"],
    }
    meal = insert("meals", meal_data)
    if not meal:
        return None
    meal = meal[0]

    if cleaned_items:
        item_rows = [{**it, "meal_id": meal["id"]} for it in cleaned_items]
        meal["meal_items"] = insert("meal_items", item_rows)
    else:
        meal["meal_items"] = []

    return meal


def update_meal(meal_id: str, meal_description: str = None,
                meal_type: str = None, logged_for: str = None):
    """Update a meal's description, type, or logged_for timestamp."""

    updates = {}
    if meal_description is not None:
        updates["meal_description"] = meal_description
    if meal_type is not None:
        if meal_type not in VALID_MEAL_TYPES:
            raise ValueError(
                f"meal_type must be one of {sorted(VALID_MEAL_TYPES)}, got {meal_type!r}")
        updates["meal_type"] = meal_type
    if logged_for is not None:
        updates["logged_for"] = logged_for
    if not updates:
        return get_meal(meal_id)
    result = update("meals", {"id": f"eq.{meal_id}"}, updates)
    return result[0] if result else None


def delete_meal(meal_id: str):
    """Delete a meal and its items. Returns the deleted meal row."""
    delete("meal_items", {"meal_id": f"eq.{meal_id}"})
    result = delete("meals", {"id": f"eq.{meal_id}"})
    return result[0] if result else None


def add_items_to_meal(meal_id: str, items: list, user_id: str = None):
    """Append items to an existing meal and refresh the meal's cached totals."""
    rows = [{**_clean_item(it, user_id), "meal_id": meal_id} for it in items]
    if not rows:
        return []
    inserted = insert("meal_items", rows)
    recalculate_meal_totals(meal_id)
    return inserted


def delete_meal_item(item_id: str):
    """Delete a single item and refresh the parent meal's cached totals."""
    item = query("meal_items", {"id": f"eq.{item_id}", "select": "meal_id"})
    result = delete("meal_items", {"id": f"eq.{item_id}"})
    if item:
        recalculate_meal_totals(item[0]["meal_id"])
    return result[0] if result else None


def recalculate_meal_totals(meal_id: str):
    """Re-sum a meal's items and write the totals back onto the meal row."""
    items = query("meal_items", {"meal_id": f"eq.{meal_id}"})
    totals = _sum_items(items)
    result = update("meals", {"id": f"eq.{meal_id}"}, {
        "calories_total": totals["calories"],
        "protein_total": totals["protein_g"],
        "carbs_total": totals["carbs_g"],
        "fat_total": totals["fat_g"],
    })
    return result[0] if result else None


def get_meal(meal_id: str):
    """Fetch a meal with its items."""
    result = query("meals", {
        "id": f"eq.{meal_id}",
        "select": "*,meal_items(*)",
    })
    return result[0] if result else None


# ---------- reads / summaries ----------

def get_daily_summary(user_id: str, target_date: str = None):
    """Get a day's meals with totals and remaining macro budget.
    `target_date` is YYYY-MM-DD; defaults to today."""

    user = get_user_by_id(user_id)
    if not user:
        return None

    if target_date:
        day = datetime.strptime(target_date, "%Y-%m-%d").date()
    else:
        day = _today()

    start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    end = start + timedelta(days=1)

    meals = query("meals", {
        "user_id": f"eq.{user_id}",
        "logged_for": f"gte.{start.isoformat()}",
        "and": f"(logged_for.lt.{end.isoformat()})",
        "select": "*,meal_items(*)",
        "order": "logged_for.asc",
    })

    totals = _sum_meal_totals(meals)

    return {
        "date": day.isoformat(),
        "meals": meals,
        "totals": totals,
        "targets": {
            "calories": user["tdee"],
            "protein_g": user["protein_target"],
            "carbs_g": user["carbs_target"],
            "fat_g": user["fat_target"],
        },
        "remaining": {
            "calories": round(float(user["tdee"] or 0) - totals["calories"], 1),
            "protein_g": round(float(user["protein_target"] or 0) - totals["protein_g"], 1),
            "carbs_g": round(float(user["carbs_target"] or 0) - totals["carbs_g"], 1),
            "fat_g": round(float(user["fat_target"] or 0) - totals["fat_g"], 1),
        },
    }


def get_meal_history(user_id: str, days: int = 7):
    """Fetch meals from the last N days (inclusive of today), newest first."""

    today = _today()
    start = datetime.combine(today - timedelta(days=days - 1),
                             datetime.min.time(), tzinfo=timezone.utc)

    return query("meals", {
        "user_id": f"eq.{user_id}",
        "logged_for": f"gte.{start.isoformat()}",
        "select": "*,meal_items(*)",
        "order": "logged_for.desc",
    })


def get_meals_in_range(user_id: str, start_date: str, end_date: str):
    """Fetch meals between two YYYY-MM-DD dates (inclusive)."""
    start = datetime.combine(
        datetime.strptime(start_date, "%Y-%m-%d").date(),
        datetime.min.time(), tzinfo=timezone.utc)
    end = datetime.combine(
        datetime.strptime(end_date, "%Y-%m-%d").date() + timedelta(days=1),
        datetime.min.time(), tzinfo=timezone.utc)

    return query("meals", {
        "user_id": f"eq.{user_id}",
        "logged_for": f"gte.{start.isoformat()}",
        "and": f"(logged_for.lt.{end.isoformat()})",
        "select": "*,meal_items(*)",
        "order": "logged_for.asc",
    })


# ---------- frequent meals ----------

def save_frequent_meal(user_id: str, alias: str, items: list):
    """Save a meal template the user can re-log with one command."""
    data = {
        "user_id": user_id,
        "alias": alias.strip(),
        "meal_items_json": [_clean_item(it, user_id) for it in items],
    }
    result = insert("user_frequent_meals", data)
    return result[0] if result else None


def get_frequent_meals(user_id: str):
    """List a user's saved frequent meals, most-used first."""
    return query("user_frequent_meals", {
        "user_id": f"eq.{user_id}",
        "order": "usage_count.desc,created_at.desc",
    })


def get_frequent_meal_by_alias(user_id: str, alias: str):
    """Find a frequent meal by alias (case-insensitive)."""
    result = query("user_frequent_meals", {
        "user_id": f"eq.{user_id}",
        "alias": f"ilike.{alias.strip()}",
    })
    return result[0] if result else None


def delete_frequent_meal(frequent_meal_id: str):
    """Remove a saved frequent meal."""
    result = delete("user_frequent_meals", {"id": f"eq.{frequent_meal_id}"})
    return result[0] if result else None


def log_frequent_meal(user_id: str, frequent_meal_id: str,
                      meal_description: str = None, meal_type: str = None,
                      logged_for: str = None):
    """Log one of the user's saved frequent meals as a fresh meal entry
    and bump its usage_count."""
    result = query("user_frequent_meals", {"id": f"eq.{frequent_meal_id}"})
    if not result:
        return None
    template = result[0]

    meal = log_meal(
        user_id,
        meal_description=meal_description or template["alias"],
        items=template["meal_items_json"],
        meal_type=meal_type,
        logged_for=logged_for,
    )

    update("user_frequent_meals", {"id": f"eq.{frequent_meal_id}"},
           {"usage_count": (template.get("usage_count") or 0) + 1})

    return meal


# ---------- helpers ----------

def _clean_item(item: dict, user_id: str = None):
    """Whitelist item fields, coerce numerics, and link to the foods table."""
    calories = float(item.get("calories") or 0)
    protein_g = float(item.get("protein_g") or 0)
    carbs_g = float(item.get("carbs_g") or 0)
    fat_g = float(item.get("fat_g") or 0)
    quantity = float(item.get("quantity") or 0) or None
    unit = item.get("unit")
    food_name = item["food_name"]

    # Look up or create the canonical food entry
    food_id = None
    if user_id:
        food = get_or_create_food(
            user_id=user_id,
            name=food_name,
            calories=calories,
            protein_g=protein_g,
            carbs_g=carbs_g,
            fat_g=fat_g,
            quantity=quantity,
            unit=unit,
        )
        if food:
            food_id = food["id"]

    result = {
        "food_name": food_name,
        "quantity": quantity,
        "unit": unit,
        "calories": calories,
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
    }
    if food_id:
        result["food_id"] = food_id
    return result


def _sum_items(items):
    """Sum a list of meal_items dicts."""
    totals = {"calories": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0}
    for it in items:
        totals["calories"] += float(it.get("calories") or 0)
        totals["protein_g"] += float(it.get("protein_g") or 0)
        totals["carbs_g"] += float(it.get("carbs_g") or 0)
        totals["fat_g"] += float(it.get("fat_g") or 0)
    return {k: round(v, 1) for k, v in totals.items()}


def _sum_meal_totals(meals):
    """Sum the cached *_total columns across a list of meal rows."""
    totals = {"calories": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0}
    for m in meals:
        totals["calories"] += float(m.get("calories_total") or 0)
        totals["protein_g"] += float(m.get("protein_total") or 0)
        totals["carbs_g"] += float(m.get("carbs_total") or 0)
        totals["fat_g"] += float(m.get("fat_total") or 0)
    return {k: round(v, 1) for k, v in totals.items()}
