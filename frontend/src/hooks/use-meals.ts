"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { getMeals, deleteMeal } from "@/lib/api"
import { useAuth } from "./use-auth"

export function useMeals(days = 7) {
  const { backendUserId } = useAuth()

  return useQuery({
    queryKey: ["meals", backendUserId, days],
    queryFn: () => getMeals(backendUserId!, days),
    enabled: !!backendUserId,
  })
}

export function useDeleteMeal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (mealId: string) => deleteMeal(mealId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["meals"] })
      queryClient.invalidateQueries({ queryKey: ["daily-summary"] })
    },
  })
}
