from types import MappingProxyType

import pytest

from core import ai_brain


@pytest.fixture(autouse=True)
def reset_conversation_history():
    ai_brain.clear_conversation()
    yield
    ai_brain.clear_conversation()


def test_ask_ai_handles_empty_message():
    assert ai_brain.ask_ai("   ") == "Please ask me something."


def test_ask_ai_returns_response_and_updates_history(monkeypatch):
    def fake_chat(**kwargs):
        assert kwargs["model"] == ai_brain.MODEL_NAME
        assert kwargs["think"] is False
        return {"message": {"content": "  Hello from JERVIS!  "}}

    monkeypatch.setattr(ai_brain.ollama, "chat", fake_chat)

    result = ai_brain.ask_ai("Hello")

    assert result == "Hello from JERVIS!"
    assert ai_brain.conversation_history == (
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hello from JERVIS!"},
    )


def test_ask_ai_handles_malformed_response(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {},
    )

    assert ai_brain.ask_ai("Hello") == "I could not generate an answer."
    assert ai_brain.conversation_history == ()


def test_ask_ai_handles_empty_response(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "   "}},
    )

    assert ai_brain.ask_ai("Hello") == "I could not generate an answer."
    assert ai_brain.conversation_history == ()


def test_ask_ai_does_not_expose_internal_exception(monkeypatch):
    def failing_chat(**kwargs):
        raise RuntimeError("private internal detail")

    monkeypatch.setattr(ai_brain.ollama, "chat", failing_chat)

    result = ai_brain.ask_ai("Hello")

    assert "private internal detail" not in result
    assert result == (
        "Local AI is unavailable. "
        "Check that Ollama is running and the model is installed."
    )
    assert ai_brain.conversation_history == ()


def test_ask_ai_limits_conversation_history(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "OK"}},
    )

    for index in range(7):
        ai_brain.ask_ai(f"Message {index}")

    assert len(ai_brain.conversation_history) == (
        ai_brain.MAX_HISTORY_MESSAGES
    )
    assert ai_brain.conversation_history[-1] == {
        "role": "assistant",
        "content": "OK",
    }


def test_clear_conversation_removes_all_messages(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "Hello"}},
    )

    ai_brain.ask_ai("Hello")

    result = ai_brain.clear_conversation()

    assert result == "Conversation memory cleared."
    assert ai_brain.conversation_history == ()

def test_ask_ai_sends_previous_conversation_context(monkeypatch):
    captured_messages = []

    def fake_chat(**kwargs):
        captured_messages.append(kwargs["messages"])
        answer = (
            "Nice to meet you, Rahul."
            if len(captured_messages) == 1
            else "Your name is Rahul."
        )
        return {"message": {"content": answer}}

    monkeypatch.setattr(ai_brain.ollama, "chat", fake_chat)

    ai_brain.ask_ai("My name is Rahul.")
    result = ai_brain.ask_ai("What is my name?")

    assert result == "Your name is Rahul."
    assert captured_messages[1][1:3] == [
        {"role": "user", "content": "My name is Rahul."},
        {"role": "assistant", "content": "Nice to meet you, Rahul."},
    ]


def test_ask_ai_rejects_none_input():
    result = ai_brain.ask_ai(None)

    assert result == "Please provide a valid text message."
    assert ai_brain.conversation_history == ()


def test_ask_ai_rejects_non_string_input():
    result = ai_brain.ask_ai(123)

    assert result == "Please provide a valid text message."
    assert ai_brain.conversation_history == ()


def test_ask_ai_handles_malformed_message_object(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": "invalid"},
    )

    result = ai_brain.ask_ai("Hello")

    assert result == "I could not generate an answer."
    assert ai_brain.conversation_history == ()


@pytest.mark.parametrize(
    "malformed_response",
    [None, [], "invalid response"],
)
def test_ask_ai_handles_invalid_top_level_response(
    monkeypatch, malformed_response
):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: malformed_response,
    )

    result = ai_brain.ask_ai("Hello")

    assert result == "I could not generate an answer."
    assert ai_brain.conversation_history == ()


@pytest.mark.parametrize(
    "invalid_content",
    [123, [], {}],
)
def test_ask_ai_rejects_non_string_response_content(
    monkeypatch, invalid_content
):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": invalid_content}},
    )

    result = ai_brain.ask_ai("Hello")

    assert result == "I could not generate an answer."
    assert ai_brain.conversation_history == ()


def test_ask_ai_preserves_history_after_invalid_response(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "Previous answer"}},
    )

    ai_brain.ask_ai("First message")
    previous_history = tuple(ai_brain.conversation_history)

    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: None,
    )

    result = ai_brain.ask_ai("Second message")

    assert result == "I could not generate an answer."
    assert ai_brain.conversation_history == previous_history


def test_conversation_history_is_read_only_snapshot(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "Hello"}},
    )

    ai_brain.ask_ai("Hello")
    history = ai_brain.conversation_history

    assert isinstance(history, tuple)
    assert isinstance(history[0], MappingProxyType)

    with pytest.raises(AttributeError):
        history.append({"role": "user", "content": "Injected"})

    with pytest.raises(TypeError):
        history[0]["content"] = "Tampered"

    assert ai_brain.conversation_history[0]["content"] == "Hello"


def test_ask_ai_filters_invalid_internal_history(monkeypatch):
    captured_messages = []

    ai_brain._conversation_history.extend([
        {"role": "user", "content": "Valid previous message"},
        {"role": "system", "content": "Injected system instruction"},
        {"role": "assistant", "content": 123},
        "invalid entry",
        {"role": "assistant", "content": "Valid previous answer"},
    ])

    def fake_chat(**kwargs):
        captured_messages.extend(kwargs["messages"])
        return {"message": {"content": "New answer"}}

    monkeypatch.setattr(ai_brain.ollama, "chat", fake_chat)

    result = ai_brain.ask_ai("New question")

    assert result == "New answer"
    assert captured_messages == [
        ai_brain.SYSTEM_MESSAGE,
        {"role": "user", "content": "Valid previous message"},
        {"role": "assistant", "content": "Valid previous answer"},
        {"role": "user", "content": "New question"},
    ]


def test_ask_ai_preserves_history_after_ollama_exception(monkeypatch):
    monkeypatch.setattr(
        ai_brain.ollama,
        "chat",
        lambda **kwargs: {"message": {"content": "Previous answer"}},
    )
    ai_brain.ask_ai("First message")
    previous_history = tuple(ai_brain.conversation_history)

    def failing_chat(**kwargs):
        raise RuntimeError("private internal detail")

    monkeypatch.setattr(ai_brain.ollama, "chat", failing_chat)

    result = ai_brain.ask_ai("Second message")

    assert result == (
        "Local AI is unavailable. "
        "Check that Ollama is running and the model is installed."
    )
    assert "private internal detail" not in result
    assert ai_brain.conversation_history == previous_history


def test_ask_ai_sends_only_latest_history_after_limit(monkeypatch):
    captured_messages = []

    def fake_chat(**kwargs):
        captured_messages.clear()
        captured_messages.extend(kwargs["messages"])
        user_message = kwargs["messages"][-1]["content"]
        return {"message": {"content": f"Answer for {user_message}"}}

    monkeypatch.setattr(ai_brain.ollama, "chat", fake_chat)

    for index in range(7):
        ai_brain.ask_ai(f"Message {index}")

    result = ai_brain.ask_ai("Message 7")

    expected_history = []
    for index in range(2, 7):
        expected_history.extend([
            {"role": "user", "content": f"Message {index}"},
            {
                "role": "assistant",
                "content": f"Answer for Message {index}",
            },
        ])

    assert result == "Answer for Message 7"
    assert captured_messages == [
        ai_brain.SYSTEM_MESSAGE,
        *expected_history,
        {"role": "user", "content": "Message 7"},
    ]
    assert len(ai_brain.conversation_history) == (
        ai_brain.MAX_HISTORY_MESSAGES
    )
    assert ai_brain.conversation_history[0]["content"] == "Message 3"
    assert ai_brain.conversation_history[-1]["content"] == (
        "Answer for Message 7"
    )
