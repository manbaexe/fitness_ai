"""Tool definitions for the Gemini function-calling agent.

Each tool wraps a service-layer function and declares its schema so Gemini
can invoke it via structured function calls. The `execute` dispatcher at the
bottom maps function-call names to their implementations.
"""

from services.meal_service import (
    log_meal, update_meal, delete_meal,
    add_items_to_meal, delete_meal_item,
    get_daily_summary, get_meal_history, get_meals_in_range,
    save_frequent_meal, get_frequent_meals, get_frequent_meal_by_alias,
    delete_frequent_meal, log_frequent_meal,
)
from services.user_service import (
    create_user, update_user_profile, get_user_by_id,
)

# ---------- Tool schemas (Gemini function declarations) ----------

ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "food_name": {"type": "string", "description": "Name of the food item"},
        "quantity": {"type": "number", "description": "Amount of the food"},
        "unit": {"type": "string", "description": "Unit of measurement (g, ml, cup, piece, etc.)"},
        "calories": {"type": "number", "description": "Calories in kcal"},
        "protein_g": {"type": "number", "description": "Protein in grams"},
        "carbs_g": {"type": "number", "description": "Carbohydrates in grams"},
        "fat_g": {"type": "number", "description": "Fat in grams"},
    },
    "required": ["food_name", "calories", "protein_g", "carbs_g", "fat_g"],
}

TOOL_DECLARATIONS = [
    # ---------- meal logging ----------
    {
        "name": "log_meal",
        "description": (
            "Log a new meal for the user. Estimate calories and macros for each "
            "item based on standard nutritional data. Always include items with "
            "their macros broken down."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "meal_description": {
                    "type": "string",
                    "description": "Short description of the overall meal (e.g. 'Chicken rice bowl')",
                },
                "items": {
                    "type": "array",
                    "items": ITEM_SCHEMA,
                    "description": "List of food items with nutritional info",
                },
                "meal_type": {
                    "type": "string",
                    "enum": ["breakfast", "lunch", "dinner", "snack"],
                    "description": "Type of meal",
                },
                "logged_for": {
                    "type": "string",
                    "description": (
                        "ISO-8601 timestamp for when the meal was eaten. "
                        "Omit to default to the current time."
                    ),
                },
            },
            "required": ["meal_description", "items"],
        },
    },
    {
        "name": "update_meal",
        "description": "Update a meal's description, type, or timestamp.",
        "parameters": {
            "type": "object",
            "properties": {
                "meal_id": {"type": "string", "description": "ID of the meal to update"},
                "meal_description": {"type": "string", "description": "New description"},
                "meal_type": {
                    "type": "string",
                    "enum": ["breakfast", "lunch", "dinner", "snack"],
                    "description": "New meal type",
                },
                "logged_for": {
                    "type": "string",
                    "description": "New ISO-8601 timestamp",
                },
            },
            "required": ["meal_id"],
        },
    },
    {
        "name": "delete_meal",
        "description": "Delete a meal and all its items permanently.",
        "parameters": {
            "type": "object",
            "properties": {
                "meal_id": {"type": "string", "description": "ID of the meal to delete"},
            },
            "required": ["meal_id"],
        },
    },
    {
        "name": "add_items_to_meal",
        "description": "Add more food items to an existing meal.",
        "parameters": {
            "type": "object",
            "properties": {
                "meal_id": {"type": "string", "description": "ID of the meal to add items to"},
                "items": {
                    "type": "array",
                    "items": ITEM_SCHEMA,
                    "description": "Food items to append",
                },
            },
            "required": ["meal_id", "items"],
        },
    },
    {
        "name": "delete_meal_item",
        "description": "Remove a single food item from a meal.",
        "parameters": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string", "description": "ID of the meal item to delete"},
            },
            "required": ["item_id"],
        },
    },

    # ---------- reads / summaries ----------
    {
        "name": "get_daily_summary",
        "description": (
            "Get the user's food diary for a specific day, including all meals, "
            "total macros consumed, daily targets, and how much is remaining. "
            "Use this to answer questions like 'what did I eat today', "
            "'how many calories do I have left', 'show my macros'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "target_date": {
                    "type": "string",
                    "description": (
                        "Date in YYYY-MM-DD format. Omit for today."
                    ),
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_meal_history",
        "description": (
            "Fetch the user's meal history for the last N days. "
            "Use for questions like 'what did I eat this week', "
            "'show my meals from the past 3 days'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "description": "Number of days to look back (default 7)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_meals_in_range",
        "description": "Fetch meals between two dates (inclusive).",
        "parameters": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
            },
            "required": ["start_date", "end_date"],
        },
    },

    # ---------- frequent meals ----------
    {
        "name": "save_frequent_meal",
        "description": (
            "Save a meal as a template so the user can quickly re-log it later. "
            "Use when the user says 'save this as my usual breakfast' or "
            "'remember this meal as protein shake'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "alias": {
                    "type": "string",
                    "description": "Short name for the saved meal (e.g. 'protein shake', 'office lunch')",
                },
                "items": {
                    "type": "array",
                    "items": ITEM_SCHEMA,
                    "description": "Food items that make up this meal",
                },
            },
            "required": ["alias", "items"],
        },
    },
    {
        "name": "get_frequent_meals",
        "description": (
            "List the user's saved frequent meals. Use when they ask "
            "'what meals do I have saved' or 'show my templates'."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "log_frequent_meal",
        "description": (
            "Log one of the user's saved frequent meals as a new entry. "
            "Use when they say 'log my protein shake' or 'I had my usual breakfast'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "alias": {
                    "type": "string",
                    "description": "Name of the saved meal to log",
                },
                "meal_type": {
                    "type": "string",
                    "enum": ["breakfast", "lunch", "dinner", "snack"],
                    "description": "Meal type for this entry",
                },
                "logged_for": {
                    "type": "string",
                    "description": "ISO-8601 timestamp; omit for now",
                },
            },
            "required": ["alias"],
        },
    },
    {
        "name": "delete_frequent_meal",
        "description": "Delete a saved frequent meal template.",
        "parameters": {
            "type": "object",
            "properties": {
                "alias": {
                    "type": "string",
                    "description": "Name of the saved meal to delete",
                },
            },
            "required": ["alias"],
        },
    },

    # ---------- user management ----------
    {
        "name": "create_user",
        "description": (
            "Create a new user profile with their body stats and fitness goal. "
            "Calculates their TDEE and macro targets automatically."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "User's name"},
                "age": {"type": "integer", "description": "Age in years"},
                "weight_kg": {"type": "number", "description": "Body weight in kg"},
                "height_cm": {"type": "number", "description": "Height in cm"},
                "activity_level": {
                    "type": "string",
                    "enum": ["sedentary", "light", "moderate", "active", "very_active"],
                    "description": "Physical activity level",
                },
                "goal": {
                    "type": "string",
                    "enum": ["cut", "maintain", "bulk"],
                    "description": "Fitness goal",
                },
            },
            "required": ["name", "age", "weight_kg", "height_cm", "activity_level", "goal"],
        },
    },
    {
        "name": "update_user_profile",
        "description": (
            "Update the user's profile (weight, height, age, activity level, goal, "
            "or timezone). TDEE and macros are recalculated if body stats change."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "updates": {
                    "type": "object",
                    "description": (
                        "Fields to update. Valid keys: weight_kg, height_cm, age, "
                        "activity_level, goal, timezone"
                    ),
                    "properties": {
                        "weight_kg": {"type": "number"},
                        "height_cm": {"type": "number"},
                        "age": {"type": "integer"},
                        "activity_level": {
                            "type": "string",
                            "enum": ["sedentary", "light", "moderate", "active", "very_active"],
                        },
                        "goal": {"type": "string", "enum": ["cut", "maintain", "bulk"]},
                        "timezone": {"type": "string"},
                    },
                },
            },
            "required": ["updates"],
        },
    },
    {
        "name": "get_user_profile",
        "description": (
            "Get the user's profile including body stats, TDEE, and macro targets. "
            "Use to answer 'what are my macros', 'show my profile', 'what's my TDEE'."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]


# ---------- Tool execution ----------

def execute(function_name: str, args: dict, user_id: str) -> dict:
    """Dispatch a Gemini function call to the appropriate service function.

    Args:
        function_name: The tool name from Gemini's function call.
        args: The arguments dict from Gemini's function call.
        user_id: The authenticated user's ID (injected by the agent layer).

    Returns:
        A dict with the result to send back to Gemini as a function response.
    """

    try:
        result = _dispatch(function_name, args, user_id)
        return {"status": "success", "data": result}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        return {"status": "error", "message": f"Internal error: {type(e).__name__}: {e}"}


def _dispatch(function_name: str, args: dict, user_id: str):
    """Route function calls to service methods."""

    # --- Meal logging ---
    if function_name == "log_meal":
        return log_meal(
            user_id=user_id,
            meal_description=args["meal_description"],
            items=args["items"],
            meal_type=args.get("meal_type"),
            logged_for=args.get("logged_for"),
        )

    if function_name == "update_meal":
        return update_meal(
            meal_id=args["meal_id"],
            meal_description=args.get("meal_description"),
            meal_type=args.get("meal_type"),
            logged_for=args.get("logged_for"),
        )

    if function_name == "delete_meal":
        return delete_meal(meal_id=args["meal_id"])

    if function_name == "add_items_to_meal":
        return add_items_to_meal(meal_id=args["meal_id"], items=args["items"])

    if function_name == "delete_meal_item":
        return delete_meal_item(item_id=args["item_id"])

    # --- Reads / summaries ---
    if function_name == "get_daily_summary":
        return get_daily_summary(
            user_id=user_id,
            target_date=args.get("target_date"),
        )

    if function_name == "get_meal_history":
        return get_meal_history(user_id=user_id, days=args.get("days", 7))

    if function_name == "get_meals_in_range":
        return get_meals_in_range(
            user_id=user_id,
            start_date=args["start_date"],
            end_date=args["end_date"],
        )

    # --- Frequent meals ---
    if function_name == "save_frequent_meal":
        return save_frequent_meal(
            user_id=user_id,
            alias=args["alias"],
            items=args["items"],
        )

    if function_name == "get_frequent_meals":
        return get_frequent_meals(user_id=user_id)

    if function_name == "log_frequent_meal":
        template = get_frequent_meal_by_alias(user_id, args["alias"])
        if not template:
            raise ValueError(f"No saved meal found with alias '{args['alias']}'")
        return log_frequent_meal(
            user_id=user_id,
            frequent_meal_id=template["id"],
            meal_type=args.get("meal_type"),
            logged_for=args.get("logged_for"),
        )

    if function_name == "delete_frequent_meal":
        template = get_frequent_meal_by_alias(user_id, args["alias"])
        if not template:
            raise ValueError(f"No saved meal found with alias '{args['alias']}'")
        return delete_frequent_meal(frequent_meal_id=template["id"])

    # --- User management ---
    if function_name == "create_user":
        return create_user(
            name=args["name"],
            age=args["age"],
            weight_kg=args["weight_kg"],
            height_cm=args["height_cm"],
            activity_level=args["activity_level"],
            goal=args["goal"],
        )

    if function_name == "update_user_profile":
        return update_user_profile(user_id=user_id, updates=args["updates"])

    if function_name == "get_user_profile":
        return get_user_by_id(user_id)

    raise ValueError(f"Unknown function: {function_name}")
