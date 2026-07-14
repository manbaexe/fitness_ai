"use client"

import { MacroRing } from "./macro-ring"
import type { DailySummary } from "@/types"

interface DailySummaryViewProps {
  data: DailySummary
}

export function DailySummaryView({ data }: DailySummaryViewProps) {
  return (
    <div className="space-y-4">
      {/* Macro rings */}
      <div className="grid grid-cols-2 gap-4 place-items-center py-4">
        <MacroRing
          label="Calories"
          current={data.totals.calories}
          target={data.targets.calories}
          color="#22c55e"
          unit="kcal"
        />
        <MacroRing
          label="Protein"
          current={data.totals.protein_g}
          target={data.targets.protein_g}
          color="#3b82f6"
          unit="g"
        />
        <MacroRing
          label="Carbs"
          current={data.totals.carbs_g}
          target={data.targets.carbs_g}
          color="#f59e0b"
          unit="g"
        />
        <MacroRing
          label="Fat"
          current={data.totals.fat_g}
          target={data.targets.fat_g}
          color="#a855f7"
          unit="g"
        />
      </div>

      {/* Remaining summary */}
      <div className="bg-gray-50 dark:bg-gray-900 rounded-xl p-4">
        <h3 className="text-sm font-medium text-gray-500 mb-2">Remaining today</h3>
        <div className="grid grid-cols-4 gap-2 text-center">
          <div>
            <p className="text-sm font-bold text-gray-900 dark:text-white">
              {Math.round(Math.max(0, data.remaining.calories))}
            </p>
            <p className="text-[10px] text-gray-400">kcal</p>
          </div>
          <div>
            <p className="text-sm font-bold text-blue-600">
              {Math.round(Math.max(0, data.remaining.protein_g))}g
            </p>
            <p className="text-[10px] text-gray-400">protein</p>
          </div>
          <div>
            <p className="text-sm font-bold text-amber-600">
              {Math.round(Math.max(0, data.remaining.carbs_g))}g
            </p>
            <p className="text-[10px] text-gray-400">carbs</p>
          </div>
          <div>
            <p className="text-sm font-bold text-purple-600">
              {Math.round(Math.max(0, data.remaining.fat_g))}g
            </p>
            <p className="text-[10px] text-gray-400">fat</p>
          </div>
        </div>
      </div>
    </div>
  )
}
