"""Core agent loop — NVIDIA NIM (OpenAI-compatible) with function calling."""

import json
from openai import OpenAI
from config import NVIDIA_API_KEY
from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DECLARATIONS, execute

# NVIDIA NIM endpoint (OpenAI-compatible)
BASE_URL = "https://integrate.api.nvidia.com/v1"
MODEL_NAME = "z-ai/glm-5.1"

client = OpenAI(base_url=BASE_URL, api_key=NVIDIA_API_KEY)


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

    while True:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )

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
            fn_args = json.loads(tool_call.function.arguments)

            # Execute the tool
            result = execute(fn_name, fn_args, user_id)

            # Append the tool result to conversation
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, default=str),
            })
