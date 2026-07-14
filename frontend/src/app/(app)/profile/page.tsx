"use client"

import { useAuth } from "@/hooks/use-auth"
import { useUser } from "@/hooks/use-user"
import { createUser, updateUser } from "@/lib/api"
import { useState, useEffect } from "react"
import { useQueryClient } from "@tanstack/react-query"

const ACTIVITY_LEVELS = [
  { value: "sedentary", label: "Sedentary (desk job)" },
  { value: "light", label: "Light (1-2x/week)" },
  { value: "moderate", label: "Moderate (3-5x/week)" },
  { value: "active", label: "Active (6-7x/week)" },
  { value: "very_active", label: "Very Active (2x/day)" },
]

const GOALS = [
  { value: "cut", label: "Cut (lose fat)" },
  { value: "maintain", label: "Maintain" },
  { value: "bulk", label: "Bulk (gain muscle)" },
]

export default function ProfilePage() {
  const { user: authUser, backendUserId, needsOnboarding, setBackendUserId, setNeedsOnboarding, signOut } = useAuth()
  const { data: profile } = useUser()
  const queryClient = useQueryClient()

  const [form, setForm] = useState({
    age: "",
    weight_kg: "",
    height_cm: "",
    activity_level: "moderate",
    goal: "maintain",
  })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState("")

  // Populate form when profile loads
  useEffect(() => {
    if (profile) {
      setForm({
        age: profile.age?.toString() || "",
        weight_kg: profile.weight_kg?.toString() || "",
        height_cm: profile.height_cm?.toString() || "",
        activity_level: profile.activity_level || "moderate",
        goal: profile.goal || "maintain",
      })
    }
  }, [profile])

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    setMessage("")

    const data = {
      age: parseInt(form.age),
      weight_kg: parseFloat(form.weight_kg),
      height_cm: parseFloat(form.height_cm),
      activity_level: form.activity_level,
      goal: form.goal,
    }

    try {
      if (needsOnboarding) {
        // Create new user
        const newUser = await createUser({
          name: authUser?.email?.split("@")[0] || "user",
          ...data,
          auth_id: authUser?.id,
        })
        setBackendUserId(newUser.id)
        setNeedsOnboarding(false)
        setMessage("✅ Profile created! Head to Dashboard to start tracking.")
      } else if (backendUserId) {
        // Update existing user
        await updateUser(backendUserId, data)
        queryClient.invalidateQueries({ queryKey: ["user"] })
        queryClient.invalidateQueries({ queryKey: ["daily-summary"] })
        setMessage("✅ Profile updated!")
      }
    } catch (err: unknown) {
      setMessage(`❌ ${err instanceof Error ? err.message : "Failed to save"}`)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-xl font-bold text-gray-900 dark:text-white">
        {needsOnboarding ? "Set Up Your Profile" : "Profile"}
      </h1>

      {needsOnboarding && (
        <p className="text-sm text-gray-500">
          We need your body stats to calculate your daily calorie and macro targets.
        </p>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Age */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Age
          </label>
          <input
            type="number"
            value={form.age}
            onChange={(e) => setForm({ ...form, age: e.target.value })}
            placeholder="25"
            required
            min="10"
            max="100"
            className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
          />
        </div>

        {/* Weight */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Weight (kg)
          </label>
          <input
            type="number"
            value={form.weight_kg}
            onChange={(e) => setForm({ ...form, weight_kg: e.target.value })}
            placeholder="75"
            required
            step="0.1"
            min="20"
            className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
          />
        </div>

        {/* Height */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Height (cm)
          </label>
          <input
            type="number"
            value={form.height_cm}
            onChange={(e) => setForm({ ...form, height_cm: e.target.value })}
            placeholder="175"
            required
            step="0.1"
            min="100"
            className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
          />
        </div>

        {/* Activity Level */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Activity Level
          </label>
          <select
            value={form.activity_level}
            onChange={(e) => setForm({ ...form, activity_level: e.target.value })}
            className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
          >
            {ACTIVITY_LEVELS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>

        {/* Goal */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Goal
          </label>
          <select
            value={form.goal}
            onChange={(e) => setForm({ ...form, goal: e.target.value })}
            className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
          >
            {GOALS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="w-full py-3 px-4 rounded-xl bg-green-600 text-white font-medium
                     hover:bg-green-700 disabled:opacity-50 transition-colors"
        >
          {saving ? "Saving..." : needsOnboarding ? "Create Profile" : "Update Profile"}
        </button>
      </form>

      {/* Message */}
      {message && (
        <p className="text-sm text-center text-gray-600 dark:text-gray-400">{message}</p>
      )}

      {/* Targets display (only if profile exists) */}
      {profile && (
        <div className="bg-gray-50 dark:bg-gray-900 rounded-xl p-4 space-y-2">
          <h3 className="text-sm font-medium text-gray-500">Your Daily Targets</h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-lg font-bold text-gray-900 dark:text-white">
                {Math.round(profile.tdee)}
              </p>
              <p className="text-xs text-gray-400">Calories (kcal)</p>
            </div>
            <div>
              <p className="text-lg font-bold text-blue-600">
                {Math.round(profile.protein_target)}g
              </p>
              <p className="text-xs text-gray-400">Protein</p>
            </div>
            <div>
              <p className="text-lg font-bold text-amber-600">
                {Math.round(profile.carbs_target)}g
              </p>
              <p className="text-xs text-gray-400">Carbs</p>
            </div>
            <div>
              <p className="text-lg font-bold text-purple-600">
                {Math.round(profile.fat_target)}g
              </p>
              <p className="text-xs text-gray-400">Fat</p>
            </div>
          </div>
        </div>
      )}

      {/* Sign out */}
      {!needsOnboarding && (
        <button
          onClick={signOut}
          className="w-full py-3 px-4 rounded-xl border border-gray-200 dark:border-gray-700
                     text-gray-600 dark:text-gray-400 font-medium hover:bg-gray-50
                     dark:hover:bg-gray-900 transition-colors"
        >
          Sign out
        </button>
      )}
    </div>
  )
}
