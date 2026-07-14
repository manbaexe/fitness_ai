"use client"

import { createContext, useContext, useEffect, useState } from "react"
import { createClient } from "@/lib/supabase"
import { getUserByAuth } from "@/lib/api"
import type { User as AuthUser, Session } from "@supabase/supabase-js"

interface AuthContextValue {
  session: Session | null
  user: AuthUser | null
  backendUserId: string | null
  isLoading: boolean
  needsOnboarding: boolean
  setBackendUserId: (id: string) => void
  setNeedsOnboarding: (v: boolean) => void
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue>({
  session: null,
  user: null,
  backendUserId: null,
  isLoading: true,
  needsOnboarding: false,
  setBackendUserId: () => {},
  setNeedsOnboarding: () => {},
  signOut: async () => {},
})

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [user, setUser] = useState<AuthUser | null>(null)
  const [backendUserId, setBackendUserId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [needsOnboarding, setNeedsOnboarding] = useState(false)

  const supabase = createClient()

  useEffect(() => {
    // Get initial session
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session)
      setUser(session?.user ?? null)
      if (session?.user) {
        resolveBackendUser(session.user.id)
      } else {
        setIsLoading(false)
      }
    })

    // Listen for auth state changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (_event, session) => {
        setSession(session)
        setUser(session?.user ?? null)
        if (session?.user) {
          resolveBackendUser(session.user.id)
        } else {
          setBackendUserId(null)
          setNeedsOnboarding(false)
          setIsLoading(false)
        }
      }
    )

    return () => subscription.unsubscribe()
  }, [])

  async function resolveBackendUser(authId: string) {
    try {
      const backendUser = await getUserByAuth(authId)
      setBackendUserId(backendUser.id)
      setNeedsOnboarding(false)
    } catch {
      // User doesn't exist in backend yet — needs onboarding
      setNeedsOnboarding(true)
      setBackendUserId(null)
    } finally {
      setIsLoading(false)
    }
  }

  async function signOut() {
    await supabase.auth.signOut()
    setBackendUserId(null)
    setNeedsOnboarding(false)
  }

  return (
    <AuthContext.Provider
      value={{
        session,
        user,
        backendUserId,
        isLoading,
        needsOnboarding,
        setBackendUserId,
        setNeedsOnboarding,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
