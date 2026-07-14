"use client"

import { useFrequentMeals, useLogFrequentMeal, useDeleteFrequentMeal } from "@/hooks/use-frequent-meals"
import { useState } from "react"
import type { FrequentMeal } from "@/types"

export default function FrequentMealsPage() {
  const { data: meals, isLoading } = useFrequentMeals()
  const logMeal = useLogFrequentMeal()
  const deleteMeal = useDeleteFrequentMeal()
  const [toast, setToast] = useState("")

  function handleQuickLog(meal: FrequentMeal) {
    logMeal.mutate(meal.id, {
      onSuccess: () => {
        setToast(`✅ Logged "${meal.alias}"`)
        setTimeout(() => setToast(""), 3000)
      },
    })
  }

  if (isLoading) {
    return (
      <div className="p-6">
        <h1 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Saved Meals</h1>
        <div className="space-y-3">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-20 bg-gray-100 dark:bg-gray-800 rounded-xl animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="p-6 space-y-4">
      <h1 className="text-xl font-bold text-gray-900 dark:text-white">Saved Meals</h1>

      {(!meals || meals.length === 0) && (
        <div className="text-center py-12 text-gray-400">
          <p className="text-3xl mb-2">⭐</p>
          <p className="text-sm">No saved meals yet.</p>
          <p className="text-xs mt-1">
            Tell the chatbot &quot;save this as my protein shake&quot; to create one!
          </p>
        </div>
      )}

      {meals?.map((meal) => (
        <div
          key={meal.id}
          className="bg-white dark:bg-gray-900 rounded-xl border border-gray-100 dark:border-gray-800 p-4"
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                {meal.alias}
              </p>
              <p className="text-xs text-gray-400 mt-0.5">
                Used {meal.usage_count} time{meal.usage_count !== 1 && "s"}
              </p>
              {meal.meal_items_json && (
                <p className="text-[10px] text-gray-400 mt-1">
                  {meal.meal_items_json.length} item{meal.meal_items_json.length !== 1 && "s"}
                  {" · "}
                  {Math.round(
                    meal.meal_items_json.reduce((sum, it) => sum + (it.calories || 0), 0)
                  )} kcal
                </p>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => handleQuickLog(meal)}
                disabled={logMeal.isPending}
                className="px-3 py-1.5 rounded-lg bg-green-600 text-white text-xs font-medium
                           hover:bg-green-700 disabled:opacity-50 transition-colors"
              >
                Log
              </button>
              <button
                onClick={() => deleteMeal.mutate(meal.id)}
                disabled={deleteMeal.isPending}
                className="p-1.5 rounded-lg text-gray-400 hover:text-red-500 hover:bg-red-50
                           dark:hover:bg-red-950 transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      ))}

      {/* Toast notification */}
      {toast && (
        <div className="fixed bottom-24 left-1/2 -translate-x-1/2 px-4 py-2 bg-gray-900 text-white text-sm rounded-full shadow-lg">
          {toast}
        </div>
      )}
    </div>
  )
}
