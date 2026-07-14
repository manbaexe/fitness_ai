"use client"

import { useAuth } from "@/hooks/use-auth"
import { BottomNav } from "@/components/bottom-nav"
import { useRouter } from "next/navigation"
import { useEffect } from "react"

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { isLoading, session, needsOnboarding } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (!isLoading && !session) {
      router.push("/login")
    }
  }, [isLoading, session, router])

  if (isLoading) {
    return (
      <div className="min-h-dvh flex items-center justify-center">
        <div className="animate-pulse text-gray-400">Loading...</div>
      </div>
    )
  }

  if (!session) return null

  // If user needs onboarding, the profile page handles it
  if (needsOnboarding) {
    return (
      <div className="min-h-dvh pb-20">
        {children}
        <BottomNav />
      </div>
    )
  }

  return (
    <div className="min-h-dvh pb-20">
      {children}
      <BottomNav />
    </div>
  )
}
