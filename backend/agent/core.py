"""Core agent loop — NVIDIA NIM (OpenAI-compatible) with function calling."""

import json
import time
from openai import OpenAI, RateLimitError
from config import NVIDIA_API_KEY
from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DECLARATIONS, execute

# NVIDIA NIM endpoint (OpenAI-compatible)
BASE_URL = "https://integrate.api.nvidia.com/v1"
MODEL_NAME = "nvidia/nemotron-3-super-120b-a12b"

client = OpenAI(base_url=BASE_URL, api_key=NVIDIA_API_KEY)


def _call_api(messages, tools):
    """Call the API with automatic retry on 429 rate limits."""
    max_retries = 4
    for attempt in range(max_retries):
        try:
            return client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=tools,
                tool_choice="auto",
            )
        except RateLimitError:
            wait = 30 * (attempt + 1)  # 30s, 60s, 90s, 120s
            print(f"  ⏳ Rate limited. Waiting {wait}s... (attempt {attempt + 1}/{max_retries})")
            time.sleep(wait)
    # Final attempt — let it raise if it fails
    return client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )


def _build_tools():
    """Convert our tool declarations into OpenAI function-calling format."""
    return [
        {"type": "function", "function": decl}
        for decl in TOOL_DECLARATIONS
    ]


def create_chat(history: list = None):
    """Create a new conversation (just a message list for OpenAI-style APIs)."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    return messages


def send_message(messages: list, user_message: str, user_id: str) -> str:
    """Send a user message and handle the tool-call loop until a text reply.

    Args:
        messages: The conversation history (mutated in place).
        user_message: The user's text input.
        user_id: Authenticated user ID (injected into every tool call).

    Returns:
        The agent's final text response.
    """

    messages.append({"role": "user", "content": user_message})

    tools = _build_tools()
    max_rounds = 3  # max tool-call rounds (prevents runaway API usage)

    for _ in range(max_rounds):
        response = _call_api(messages, tools)

        choice = response.choices[0]
        message = choice.message

        # Append the assistant's message to history
        messages.append(message.model_dump())

        # If no tool calls, we have the final text response
        if not message.tool_calls:
            return message.content or ""

        # Process each tool call
        for tool_call in message.tool_calls:
            fn_name = tool_call.function.name
            fn_args_raw = tool_call.function.arguments

            try:
                fn_args = json.loads(fn_args_raw)
            except json.JSONDecodeError as e:
                # Model produced malformed JSON — send error back so it can retry
                print(f"  ⚠️  Bad JSON from model for {fn_name}: {e}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps({
                        "status": "error",
                        "message": f"Invalid JSON in arguments: {e}. Please fix and retry.",
                    }),
                })
                continue

            # Execute the tool
            print(f"  🔧 Calling {fn_name}...")
            result = execute(fn_name, fn_args, user_id)

            if result.get("status") == "error":
                print(f"  ❌ {fn_name} failed: {result['message']}")
            else:
                print(f"  ✅ {fn_name} succeeded")

            # Append the tool result to conversation
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, default=str),
            })

    return "I'm having trouble completing this request. Please try again."
