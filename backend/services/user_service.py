from db.client import query, insert, update
from datetime import datetime


def create_user(name: str, age: int, weight_kg: float, height_cm: float,
                activity_level: str, goal: str, auth_id: str = None):
    "Create a new user and calculate their TDEE and macro targets."

    tdee = calculate_tdee(weight_kg, height_cm, age, activity_level, goal)
    protein, carbs, fat = calculate_macros(weight_kg, tdee, goal)

    data = {
        "name": name.lower().strip(),
        "age": age,
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "activity_level": activity_level,
        "goal": goal,
        "tdee": tdee,
        "protein_target": protein,
        "carbs_target": carbs,
        "fat_target": fat,
        "timezone": "Asia/Kolkata"
    }
    if auth_id:
        data["auth_id"] = auth_id

    result = insert("users", data)
    return result[0] if result else None


def get_user_by_name(name: str):
    "Fetch a user by their name."
    result = query("users", {"name": f"eq.{name.lower().strip()}"})
    return result[0] if result else None


def get_user_by_auth_id(auth_id: str):
    "Fetch a user by their Supabase auth ID."
    result = query("users", {"auth_id": f"eq.{auth_id}"})
    return result[0] if result else None


def update_user_profile(user_id: str, updates: dict):
    "Update user profile fields. Recalculates TDEE if body stats change."

    # If weight, height, age, activity, or goal changed, recalculate
    needs_recalc = any(k in updates for k in
                       ["weight_kg", "height_cm", "age", "activity_level", "goal"])

    if needs_recalc:
        user = get_user_by_id(user_id)
        merged = {**user, **updates}
        tdee = calculate_tdee(merged["weight_kg"], merged["height_cm"],
                              merged["age"], merged["activity_level"], merged["goal"])
        protein, carbs, fat = calculate_macros(merged["weight_kg"], tdee, merged["goal"])
        updates["tdee"] = tdee
        updates["protein_target"] = protein
        updates["carbs_target"] = carbs
        updates["fat_target"] = fat

    result = update("users", {"id": f"eq.{user_id}"}, updates)
    return result[0] if result else None


def get_user_by_id(user_id: str):
    "Fetch a user by their ID."
    result = query("users", {"id": f"eq.{user_id}"})
    return result[0] if result else None


def calculate_tdee(weight_kg: float, height_cm: float, age: int,
                   activity_level: str, goal: str) -> float:
    """Calculate Total Daily Energy Expenditure using Mifflin-St Jeor equation."""

    # Mifflin-St Jeor (using male formula as default — we can add gender later)
    bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5

    multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9
    }

    tdee = bmr * multipliers.get(activity_level, 1.55)

    # Adjust for goal
    if goal == "cut":
        tdee -= 500  # 500 cal deficit
    elif goal == "bulk":
        tdee += 300  # 300 cal surplus

    return round(tdee, 0)


def calculate_macros(weight_kg: float, tdee: float, goal: str):
    """Calculate daily macro targets based on goal."""

    if goal == "cut":
        protein = weight_kg * 2.2  # high protein to preserve muscle
        fat = weight_kg * 0.9
    elif goal == "bulk":
        protein = weight_kg * 1.8
        fat = weight_kg * 1.0
    else:  # maintain
        protein = weight_kg * 1.8
        fat = weight_kg * 1.0

    # Remaining calories go to carbs
    protein_cals = protein * 4
    fat_cals = fat * 9
    remaining_cals = tdee - protein_cals - fat_cals
    carbs = remaining_cals / 4

    return round(protein, 0), round(carbs, 0), round(fat, 0)
