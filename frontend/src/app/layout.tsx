import type { Metadata, Viewport } from "next"
import { Providers } from "@/providers"
import "./globals.css"

export const metadata: Metadata = {
  title: "FitBot — AI Nutrition Tracker",
  description: "Track your meals with AI. Log food with natural language and hit your macro targets.",
  manifest: "/manifest.json",
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  themeColor: "#16a34a",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="min-h-dvh bg-white dark:bg-gray-950">
        <Providers>{children}</Providers>
      </body>
    </html>
  )
}
