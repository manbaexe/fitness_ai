"use client"

import { useState, useCallback } from "react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { sendChatMessage } from "@/lib/api"
import { useAuth } from "./use-auth"
import type { ChatMessage } from "@/types"

const STORAGE_KEY = "fitness-ai-chat"
const MAX_MESSAGES = 20

function loadMessages(userId: string): ChatMessage[] {
  if (typeof window === "undefined") return []
  try {
    const stored = localStorage.getItem(`${STORAGE_KEY}-${userId}`)
    return stored ? JSON.parse(stored) : []
  } catch {
    return []
  }
}

function saveMessages(userId: string, messages: ChatMessage[]) {
  if (typeof window === "undefined") return
  localStorage.setItem(`${STORAGE_KEY}-${userId}`, JSON.stringify(messages))
}

export function useChat() {
  const { backendUserId } = useAuth()
  const queryClient = useQueryClient()
  const [messages, setMessages] = useState<ChatMessage[]>(() =>
    backendUserId ? loadMessages(backendUserId) : []
  )

  // Re-load messages when userId becomes available
  const initMessages = useCallback((userId: string) => {
    setMessages(loadMessages(userId))
  }, [])

  const mutation = useMutation({
    mutationFn: (userMessage: string) => {
      // Build history from messages (exclude the latest user message we're about to add)
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }))

      return sendChatMessage({
        user_id: backendUserId!,
        message: userMessage,
        history,
      })
    },
    onSuccess: (data, userMessage) => {
      const newMessages: ChatMessage[] = [
        ...messages,
        { role: "user", content: userMessage },
        { role: "assistant", content: data.reply },
      ].slice(-MAX_MESSAGES)

      setMessages(newMessages)
      if (backendUserId) saveMessages(backendUserId, newMessages)

      // The AI might have logged a meal — invalidate dashboard data
      queryClient.invalidateQueries({ queryKey: ["daily-summary"] })
      queryClient.invalidateQueries({ queryKey: ["meals"] })
    },
  })

  function sendMessage(text: string) {
    // Optimistically add user message
    const optimistic: ChatMessage[] = [
      ...messages,
      { role: "user", content: text },
    ]
    setMessages(optimistic)
    mutation.mutate(text)
  }

  function clearChat() {
    setMessages([])
    if (backendUserId) saveMessages(backendUserId, [])
  }

  return {
    messages,
    sendMessage,
    clearChat,
    isLoading: mutation.isPending,
    initMessages,
  }
}
