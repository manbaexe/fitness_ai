"use client"

import { useMeals, useDeleteMeal } from "@/hooks/use-meals"
import { formatDate, formatTime } from "@/lib/utils"
import { useState } from "react"
import type { Meal } from "@/types"

export default function MealsPage() {
  const { data: meals, isLoading } = useMeals(14)
  const deleteMeal = useDeleteMeal()
  const [expandedId, setExpandedId] = useState<string | null>(null)

  if (isLoading) {
    return (
      <div className="p-6">
        <h1 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Meal History</h1>
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-100 dark:bg-gray-800 rounded-xl animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  // Group meals by date
  const grouped = groupByDate(meals || [])

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-xl font-bold text-gray-900 dark:text-white">Meal History</h1>

      {(!meals || meals.length === 0) && (
        <div className="text-center py-12 text-gray-400">
          <p className="text-3xl mb-2">📋</p>
          <p className="text-sm">No meals logged yet.</p>
        </div>
      )}

      {Object.entries(grouped).map(([date, dayMeals]) => (
        <div key={date} className="space-y-2">
          <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider px-1">
            {formatDate(date)}
          </h2>
          {dayMeals.map((meal) => (
            <MealCard
              key={meal.id}
              meal={meal}
              isExpanded={expandedId === meal.id}
              onToggle={() => setExpandedId(expandedId === meal.id ? null : meal.id)}
              onDelete={() => deleteMeal.mutate(meal.id)}
              isDeleting={deleteMeal.isPending}
            />
          ))}
        </div>
      ))}
    </div>
  )
}

function MealCard({
  meal,
  isExpanded,
  onToggle,
  onDelete,
  isDeleting,
}: {
  meal: Meal
  isExpanded: boolean
  onToggle: () => void
  onDelete: () => void
  isDeleting: boolean
}) {
  return (
    <div className="bg-white dark:bg-gray-900 rounded-xl border border-gray-100 dark:border-gray-800 overflow-hidden">
      {/* Summary row */}
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between p-3 text-left"
      >
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
            {meal.meal_description}
          </p>
          <p className="text-xs text-gray-400">
            {formatTime(meal.logged_for)}
            {meal.meal_type && <span className="ml-2 capitalize">{meal.meal_type}</span>}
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
      </button>

      {/* Expanded detail */}
      {isExpanded && (
        <div className="px-3 pb-3 border-t border-gray-50 dark:border-gray-800">
          {meal.meal_items && meal.meal_items.length > 0 && (
            <div className="mt-2 space-y-1">
              {meal.meal_items.map((item) => (
                <div key={item.id} className="flex justify-between text-xs text-gray-500">
                  <span className="capitalize">{item.food_name}</span>
                  <span>{Math.round(item.calories)} kcal</span>
                </div>
              ))}
            </div>
          )}
          <button
            onClick={onDelete}
            disabled={isDeleting}
            className="mt-3 text-xs text-red-500 hover:text-red-700 disabled:opacity-50"
          >
            Delete meal
          </button>
        </div>
      )}
    </div>
  )
}

function groupByDate(meals: Meal[]): Record<string, Meal[]> {
  const groups: Record<string, Meal[]> = {}
  for (const meal of meals) {
    const date = meal.logged_for.split("T")[0]
    if (!groups[date]) groups[date] = []
    groups[date].push(meal)
  }
  return groups
}
