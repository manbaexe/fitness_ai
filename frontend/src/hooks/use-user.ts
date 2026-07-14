"use client"

import { useQuery } from "@tanstack/react-query"
import { getUser } from "@/lib/api"
import { useAuth } from "./use-auth"

export function useUser() {
  const { backendUserId } = useAuth()

  return useQuery({
    queryKey: ["user", backendUserId],
    queryFn: () => getUser(backendUserId!),
    enabled: !!backendUserId,
  })
}
