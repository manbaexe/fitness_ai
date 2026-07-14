"use client"

import { useQuery } from "@tanstack/react-query"
import { getDailySummary } from "@/lib/api"
import { useAuth } from "./use-auth"

export function useDailySummary(date?: string) {
  const { backendUserId } = useAuth()

  return useQuery({
    queryKey: ["daily-summary", backendUserId, date],
    queryFn: () => getDailySummary(backendUserId!, date),
    enabled: !!backendUserId,
    staleTime: 30_000, // 30 seconds — refetch on window focus
    refetchOnWindowFocus: true,
  })
}
