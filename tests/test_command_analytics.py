import json

import core.command_analytics as analytics


def test_record_command_redacts_sensitive_data(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        analytics,
        "DATA_DIR",
        tmp_path,
    )
    monkeypatch.setattr(
        analytics,
        "ANALYTICS_FILE",
        tmp_path / "command_analytics.json",
    )

    result = analytics.record_command(
        "login password=secret123 api_key=xyz789"
    )

    assert result is True

    data = json.loads(
        analytics.ANALYTICS_FILE.read_text(
            encoding="utf-8",
        )
    )

    stored_command = data["commands"][0]["command"]

    assert "secret123" not in stored_command
    assert "xyz789" not in stored_command
    assert "[REDACTED]" in stored_command


def test_record_command_preserves_normal_commands(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        analytics,
        "DATA_DIR",
        tmp_path,
    )
    monkeypatch.setattr(
        analytics,
        "ANALYTICS_FILE",
        tmp_path / "command_analytics.json",
    )

    result = analytics.record_command(
        "open youtube"
    )

    assert result is True

    data = json.loads(
        analytics.ANALYTICS_FILE.read_text(
            encoding="utf-8",
        )
    )

    assert data["commands"][0]["command"] == "open youtube"
