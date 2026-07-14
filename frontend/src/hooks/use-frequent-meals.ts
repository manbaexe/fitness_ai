"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { getFrequentMeals, logFrequentMeal, deleteFrequentMeal } from "@/lib/api"
import { useAuth } from "./use-auth"

export function useFrequentMeals() {
  const { backendUserId } = useAuth()

  return useQuery({
    queryKey: ["frequent-meals", backendUserId],
    queryFn: () => getFrequentMeals(backendUserId!),
    enabled: !!backendUserId,
  })
}

export function useLogFrequentMeal() {
  const queryClient = useQueryClient()
  const { backendUserId } = useAuth()

  return useMutation({
    mutationFn: (frequentMealId: string) =>
      logFrequentMeal(frequentMealId, { user_id: backendUserId! }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["meals"] })
      queryClient.invalidateQueries({ queryKey: ["daily-summary"] })
      queryClient.invalidateQueries({ queryKey: ["frequent-meals"] })
    },
  })
}

export function useDeleteFrequentMeal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (frequentMealId: string) => deleteFrequentMeal(frequentMealId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["frequent-meals"] })
    },
  })
}
