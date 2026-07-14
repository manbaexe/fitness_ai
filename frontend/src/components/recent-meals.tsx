"use client"

import { formatTime } from "@/lib/utils"
import type { Meal } from "@/types"

interface RecentMealsProps {
  meals: Meal[]
}

export function RecentMeals({ meals }: RecentMealsProps) {
  if (meals.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400">
        <p className="text-3xl mb-2">🍽️</p>
        <p className="text-sm">No meals logged today.</p>
        <p className="text-sm">Go to Chat to log your first meal!</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-medium text-gray-500 px-1">Today&apos;s meals</h3>
      {meals.map((meal) => (
        <div
          key={meal.id}
          className="flex items-center justify-between p-3 bg-white dark:bg-gray-900 rounded-xl border border-gray-100 dark:border-gray-800"
        >
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
              {meal.meal_description}
            </p>
            <p className="text-xs text-gray-400">
              {formatTime(meal.logged_for)}
              {meal.meal_type && (
                <span className="ml-2 capitalize">{meal.meal_type}</span>
              )}
            </p>
          </div>
          <div className="text-right ml-3">
            <p className="text-sm font-semibold text-gray-900 dark:text-white">
              {Math.round(meal.calories_total)} kcal
            </p>
            <p className="text-[10px] text-gray-400">
              {Math.round(meal.protein_total)}p · {Math.round(meal.carbs_total)}c · {Math.round(meal.fat_total)}f
            </p>
          </div>
        </div>
      ))}
    </div>
  )
}
