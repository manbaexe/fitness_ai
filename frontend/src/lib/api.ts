// API client — thin fetch wrapper for the backend

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  })

  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(res.status, body.detail || "Request failed")
  }

  return res.json()
}

// ─── Users ──────────────────────────────────────────────

export function getUserByAuth(authId: string) {
  return request<import("@/types").User>(`/users/by-auth/${authId}`)
}

export function getUser(userId: string) {
  return request<import("@/types").User>(`/users/${userId}`)
}

export function createUser(data: {
  name: string
  age: number
  weight_kg: number
  height_cm: number
  activity_level: string
  goal: string
  auth_id?: string
}) {
  return request<import("@/types").User>("/users", {
    method: "POST",
    body: JSON.stringify(data),
  })
}

export function updateUser(userId: string, data: Record<string, unknown>) {
  return request<import("@/types").User>(`/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  })
}

// ─── Summary ────────────────────────────────────────────

export function getDailySummary(userId: string, date?: string) {
  const params = new URLSearchParams({ user_id: userId })
  if (date) params.set("date", date)
  return request<import("@/types").DailySummary>(`/summary/daily?${params}`)
}

// ─── Meals ──────────────────────────────────────────────

export function getMeals(userId: string, days = 7) {
  const params = new URLSearchParams({ user_id: userId, days: days.toString() })
  return request<import("@/types").Meal[]>(`/meals?${params}`)
}

export function deleteMeal(mealId: string) {
  return request<{ status: string }>(`/meals/${mealId}`, { method: "DELETE" })
}

// ─── Frequent Meals ─────────────────────────────────────

export function getFrequentMeals(userId: string) {
  const params = new URLSearchParams({ user_id: userId })
  return request<import("@/types").FrequentMeal[]>(`/frequent-meals?${params}`)
}

export function logFrequentMeal(frequentMealId: string, data: {
  user_id: string
  meal_type?: string
}) {
  return request<import("@/types").Meal>(`/frequent-meals/${frequentMealId}/log`, {
    method: "POST",
    body: JSON.stringify(data),
  })
}

export function deleteFrequentMeal(frequentMealId: string) {
  return request<{ status: string }>(`/frequent-meals/${frequentMealId}`, {
    method: "DELETE",
  })
}

// ─── Chat ───────────────────────────────────────────────

export function sendChatMessage(data: {
  user_id: string
  message: string
  history?: Array<{ role: string; content: string }>
}) {
  return request<{ reply: string; history: Array<{ role: string; content: string }> }>(
    "/chat",
    { method: "POST", body: JSON.stringify(data) }
  )
}
