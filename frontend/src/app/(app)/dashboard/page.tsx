"use client"

import { useDailySummary } from "@/hooks/use-daily-summary"
import { useAuth } from "@/hooks/use-auth"
import { DailySummaryView } from "@/components/daily-summary"
import { RecentMeals } from "@/components/recent-meals"
import { useRouter } from "next/navigation"
import { useEffect } from "react"

export default function DashboardPage() {
  const { needsOnboarding } = useAuth()
  const { data, isLoading, error } = useDailySummary()
  const router = useRouter()

  useEffect(() => {
    if (needsOnboarding) {
      router.push("/profile")
    }
  }, [needsOnboarding, router])

  if (needsOnboarding) return null

  if (isLoading) {
    return (
      <div className="p-6 space-y-6">
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <div className="animate-pulse space-y-4">
          <div className="grid grid-cols-2 gap-4 place-items-center py-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="w-24 h-24 rounded-full bg-gray-100 dark:bg-gray-800" />
            ))}
          </div>
          <div className="h-20 bg-gray-100 dark:bg-gray-800 rounded-xl" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6">
        <h1 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Dashboard</h1>
        <p className="text-red-500">Failed to load summary. Is the backend running?</p>
      </div>
    )
  }

  if (!data) return null

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-xl font-bold text-gray-900 dark:text-white">
        Today&apos;s Progress
      </h1>
      <DailySummaryView data={data} />
      <RecentMeals meals={data.meals} />
    </div>
  )
}
