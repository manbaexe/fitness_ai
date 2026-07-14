// TypeScript interfaces matching the backend API responses

export interface User {
  id: string
  name: string
  age: number
  weight_kg: number
  height_cm: number
  activity_level: "sedentary" | "light" | "moderate" | "active" | "very_active"
  goal: "cut" | "maintain" | "bulk"
  tdee: number
  protein_target: number
  carbs_target: number
  fat_target: number
  auth_id?: string
  timezone?: string
  created_at?: string
  updated_at?: string
}

export interface MealItem {
  id: string
  meal_id: string
  food_name: string
  quantity: number | null
  unit: string | null
  calories: number
  protein_g: number
  carbs_g: number
  fat_g: number
}

export interface Meal {
  id: string
  user_id: string
  meal_description: string
  meal_type: "breakfast" | "lunch" | "dinner" | "snack" | null
  logged_for: string
  created_at: string
  calories_total: number
  protein_total: number
  carbs_total: number
  fat_total: number
  meal_items?: MealItem[]
}

export interface MacroTotals {
  calories: number
  protein_g: number
  carbs_g: number
  fat_g: number
}

export interface DailySummary {
  date: string
  meals: Meal[]
  totals: MacroTotals
  targets: MacroTotals
  remaining: MacroTotals
}

export interface FrequentMeal {
  id: string
  user_id: string
  alias: string
  meal_items_json: MealItem[]
  usage_count: number
  created_at: string
}

export interface ChatMessage {
  role: "user" | "assistant"
  content: string
}
