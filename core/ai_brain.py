from types import MappingProxyType

import ollama

MODEL_NAME = "qwen3:0.6b"
MAX_HISTORY_MESSAGES = 10

SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        "You are JERVIS, a helpful personal AI assistant. "
        "Answer clearly and concisely. "
        "Use recent conversation context for follow-up questions. "
        "Your name is JERVIS."
    ),
}

_conversation_history = []


def __getattr__(name):
    if name == "conversation_history":
        return tuple(
            MappingProxyType(dict(message))
            for message in _conversation_history
        )
    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )


def _get_valid_history():
    valid_messages = []

    for entry in _conversation_history:
        if not isinstance(entry, dict):
            continue

        role = entry.get("role")
        content = entry.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        valid_messages.append({
            "role": role,
            "content": content,
        })

    return valid_messages


def ask_ai(user_message):
    if not isinstance(user_message, str):
        return "Please provide a valid text message."

    user_message = user_message.strip()

    if not user_message:
        return "Please ask me something."

    try:
        messages = [
            SYSTEM_MESSAGE,
            *_get_valid_history(),
            {
                "role": "user",
                "content": user_message,
            },
        ]

        response = ollama.chat(
            model=MODEL_NAME,
            messages=messages,
            think=False,
        )

        message = (
            response.get("message")
            if isinstance(response, dict)
            else None
        )

        content = (
            message.get("content")
            if isinstance(message, dict)
            else None
        )

        if not isinstance(content, str):
            return "I could not generate an answer."

        answer = content.strip()

        if not answer:
            return "I could not generate an answer."

        _conversation_history.append({
            "role": "user",
            "content": user_message,
        })

        _conversation_history.append({
            "role": "assistant",
            "content": answer,
        })

        if len(_conversation_history) > MAX_HISTORY_MESSAGES:
            del _conversation_history[:-MAX_HISTORY_MESSAGES]

        return answer

    except Exception:
        return (
            "Local AI is unavailable. "
            "Check that Ollama is running and the model is installed."
        )


def clear_conversation():
    _conversation_history.clear()
    return "Conversation memory cleared."


if __name__ == "__main__":
    print(
        ask_ai("Hello. Introduce yourself in one sentence.")
    )
