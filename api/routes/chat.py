"""Chat route — conversational AI endpoint wrapping the agent loop."""

from fastapi import APIRouter, HTTPException
from api.schemas import ChatRequest
from agent.core import create_chat, send_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("")
def chat_route(body: ChatRequest):
    """Send a message to the AI agent and get a response.

    Stateless per request — pass `history` to maintain conversation context
    across calls (the client owns the conversation state).
    """
    messages = create_chat(history=body.history)

    try:
        reply = send_message(messages, body.message, user_id=body.user_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Agent error: {e}")

    # Return the reply + updated history so client can send it back next time
    return {
        "reply": reply,
        "history": messages[1:],  # exclude system prompt
    }
