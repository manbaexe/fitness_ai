"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, Field
from typing import Optional


# ---------- Users ----------

class CreateUserRequest(BaseModel):
    name: str
    age: int = Field(ge=10, le=100)
    weight_kg: float = Field(gt=0)
    height_cm: float = Field(gt=0)
    activity_level: str = Field(pattern=r"^(sedentary|light|moderate|active|very_active)$")
    goal: str = Field(pattern=r"^(cut|maintain|bulk)$")
    auth_id: Optional[str] = None


class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=10, le=100)
    weight_kg: Optional[float] = Field(default=None, gt=0)
    height_cm: Optional[float] = Field(default=None, gt=0)
    activity_level: Optional[str] = Field(default=None, pattern=r"^(sedentary|light|moderate|active|very_active)$")
    goal: Optional[str] = Field(default=None, pattern=r"^(cut|maintain|bulk)$")


# ---------- Meals ----------

class MealItemInput(BaseModel):
    food_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    calories: float = 0
    protein_g: float = 0
    carbs_g: float = 0
    fat_g: float = 0


class LogMealRequest(BaseModel):
    user_id: str
    meal_description: str
    items: list[MealItemInput]
    meal_type: Optional[str] = Field(default=None, pattern=r"^(breakfast|lunch|dinner|snack)$")
    logged_for: Optional[str] = None


class UpdateMealRequest(BaseModel):
    meal_description: Optional[str] = None
    meal_type: Optional[str] = Field(default=None, pattern=r"^(breakfast|lunch|dinner|snack)$")
    logged_for: Optional[str] = None


class AddItemsRequest(BaseModel):
    user_id: str
    items: list[MealItemInput]


# ---------- Frequent Meals ----------

class SaveFrequentMealRequest(BaseModel):
    user_id: str
    alias: str
    items: list[MealItemInput]


class LogFrequentMealRequest(BaseModel):
    user_id: str
    meal_description: Optional[str] = None
    meal_type: Optional[str] = Field(default=None, pattern=r"^(breakfast|lunch|dinner|snack)$")
    logged_for: Optional[str] = None


# ---------- Chat ----------

class ChatRequest(BaseModel):
    user_id: str
    message: str
    history: Optional[list[dict]] = None
