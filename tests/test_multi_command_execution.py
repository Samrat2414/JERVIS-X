from core import brain


def test_process_command_executes_multiple_commands_in_order(monkeypatch):
    calls = []

    monkeypatch.setattr(
        brain, "open_website",
        lambda name: calls.append(("open_website", name)) or "YouTube opened",
    )
    monkeypatch.setattr(
        brain, "volume_up",
        lambda: calls.append(("volume_up", None)) or "Volume increased",
    )

    result = brain.process_command(
        "open youtube and increase volume"
    )

    assert calls == [
        ("open_website", "youtube"),
        ("volume_up", None),
    ]
    assert "YouTube opened" in result
    assert "Volume increased" in result


def test_process_command_rejects_invalid_sequence_without_execution(monkeypatch):
    calls = []

    monkeypatch.setattr(
        brain, "open_website",
        lambda name: calls.append(name) or "YouTube opened",
    )

    result = brain.process_command("open youtube and dance")

    assert calls == []
    assert "invalid" in result.lower()


def test_process_command_keeps_search_query_as_one_command(monkeypatch):
    calls = []

    monkeypatch.setattr(
        brain, "search_youtube",
        lambda query: calls.append(query) or "Search completed",
    )

    result = brain.process_command(
        "search youtube for cats and then dogs"
    )

    assert calls == ["cats and then dogs"]
    assert result == "Search completed"

def test_process_command_rejects_unsupported_recognized_intent_without_execution(monkeypatch):
    calls = []

    monkeypatch.setattr(
        brain, "open_website",
        lambda name: calls.append(name) or "YouTube opened",
    )

    result = brain.process_command(
        "open youtube and what time is it"
    )

    assert calls == []
    assert "invalid" in result.lower()
    assert "no commands were executed" in result.lower()
