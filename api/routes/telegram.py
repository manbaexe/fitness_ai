"""Telegram bot — webhook handler integrated into the FastAPI app."""

import os
import json
import httpx
from fastapi import APIRouter, Request
from agent.core import create_chat, send_message
from services.user_service import get_user_by_name, create_user

router = APIRouter(tags=["telegram"])


def _get_telegram_api() -> str:
    """Build Telegram API base URL at call time (not import time)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    return f"https://api.telegram.org/bot{token}"

# In-memory conversation store (keyed by telegram chat_id)
# For production, move this to Redis or Supabase
_conversations: dict[int, dict] = {}


def _send_telegram_message(chat_id: int, text: str):
    """Send a text message back to the Telegram user."""
    api = _get_telegram_api()
    with httpx.Client() as client:
        client.post(f"{api}/sendMessage", json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown",
        })


def _transcribe_voice(file_id: str) -> str:
    """Download a Telegram voice message and transcribe it using NVIDIA NIM."""
    api = _get_telegram_api()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    with httpx.Client() as client:
        # Get file path from Telegram
        resp = client.get(f"{api}/getFile", params={"file_id": file_id})
        file_path = resp.json()["result"]["file_path"]

        # Download the audio file
        audio_resp = client.get(
            f"https://api.telegram.org/file/bot{token}/{file_path}"
        )
        audio_bytes = audio_resp.content

    # Use OpenAI-compatible Whisper endpoint on NVIDIA NIM
    from openai import OpenAI
    whisper_client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.getenv("NVIDIA_API_KEY"),
    )

    # Write temp file for the API (Whisper needs a file-like object)
    import tempfile, os
    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
        f.write(audio_bytes)
        temp_path = f.name

    try:
        with open(temp_path, "rb") as audio_file:
            transcript = whisper_client.audio.transcriptions.create(
                model="nvidia/parakeet-ctc-1.1b-asr",
                file=audio_file,
            )
        return transcript.text
    except Exception:
        # Fallback: if NVIDIA STT fails, tell user to type instead
        return None
    finally:
        os.unlink(temp_path)


def _get_or_create_user(chat_id: int, first_name: str) -> str | None:
    """Get user_id for a Telegram chat. Returns None if user needs onboarding."""
    if chat_id in _conversations and _conversations[chat_id].get("user_id"):
        return _conversations[chat_id]["user_id"]

    # Try to find user by telegram username (stored as name)
    user = get_user_by_name(f"tg_{chat_id}")
    if user:
        if chat_id not in _conversations:
            _conversations[chat_id] = {"history": [], "user_id": user["id"]}
        else:
            _conversations[chat_id]["user_id"] = user["id"]
        return user["id"]

    return None


@router.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    """Handle incoming Telegram updates (messages and voice notes)."""
    body = await request.json()

    message = body.get("message")
    if not message:
        return {"ok": True}

    chat_id = message["chat"]["id"]
    first_name = message["from"].get("first_name", "friend")

    # Handle voice messages
    if "voice" in message:
        _send_telegram_message(chat_id, "🎙️ Transcribing your voice...")
        text = _transcribe_voice(message["voice"]["file_id"])
        if not text:
            _send_telegram_message(chat_id, "Couldn't transcribe that. Try typing instead?")
            return {"ok": True}
    else:
        text = message.get("text", "")

    if not text:
        return {"ok": True}

    # Handle /start command
    if text.strip() == "/start":
        _send_telegram_message(
            chat_id,
            "Hey! 👋 I'm your fitness nutrition assistant.\n\n"
            "To get started, I need to set up your profile. Send me:\n"
            "`/setup age weight_kg height_cm activity_level goal`\n\n"
            "Example: `/setup 25 75 175 moderate cut`\n\n"
            "Activity levels: sedentary, light, moderate, active, very_active\n"
            "Goals: cut, maintain, bulk"
        )
        return {"ok": True}

    # Handle /setup command
    if text.strip().startswith("/setup"):
        parts = text.strip().split()
        if len(parts) != 6:
            _send_telegram_message(chat_id, "Usage: `/setup age weight_kg height_cm activity_level goal`")
            return {"ok": True}

        try:
            _, age, weight, height, activity, goal = parts
            user = create_user(
                name=f"tg_{chat_id}",
                age=int(age),
                weight_kg=float(weight),
                height_cm=float(height),
                activity_level=activity,
                goal=goal,
            )
            _conversations[chat_id] = {"history": [], "user_id": user["id"]}
            _send_telegram_message(
                chat_id,
                f"✅ Profile created!\n\n"
                f"📊 Your targets:\n"
                f"• Calories: {user['tdee']} kcal\n"
                f"• Protein: {user['protein_target']}g\n"
                f"• Carbs: {user['carbs_target']}g\n"
                f"• Fat: {user['fat_target']}g\n\n"
                f"Now just tell me what you eat! E.g., \"I had 2 eggs and toast for breakfast\""
            )
        except Exception as e:
            _send_telegram_message(chat_id, f"❌ Error: {e}")
        return {"ok": True}

    # Check if user exists
    user_id = _get_or_create_user(chat_id, first_name)
    if not user_id:
        _send_telegram_message(
            chat_id,
            "You haven't set up your profile yet!\n"
            "Send `/setup age weight_kg height_cm activity_level goal`"
        )
        return {"ok": True}

    # Chat with the agent
    if chat_id not in _conversations:
        _conversations[chat_id] = {"history": [], "user_id": user_id}

    conv = _conversations[chat_id]
    messages = create_chat(history=conv["history"])

    try:
        reply = send_message(messages, text, user_id=user_id)
        # Keep history (trim to last 20 messages to avoid token overflow)
        conv["history"] = messages[1:][-20:]
    except Exception as e:
        reply = f"Something went wrong: {e}"

    _send_telegram_message(chat_id, reply)
    return {"ok": True}