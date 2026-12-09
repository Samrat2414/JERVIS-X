import json

import pytest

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


def test_load_data_recovers_invalid_field_types(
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

    analytics.ANALYTICS_FILE.write_text(
        json.dumps(
            {
                "total_commands": "invalid",
                "commands": "not-a-list",
                "session_commands": None,
                "session_started": 123,
            }
        ),
        encoding="utf-8",
    )

    data = analytics._load_data()

    assert data["total_commands"] == 0
    assert data["commands"] == []
    assert data["session_commands"] == 0
    assert isinstance(data["session_started"], str)


def test_load_data_filters_invalid_command_entries(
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

    analytics.ANALYTICS_FILE.write_text(
        json.dumps(
            {
                "total_commands": 3,
                "commands": [
                    {
                        "command": "open youtube",
                        "timestamp": "2026-12-09T10:00:00",
                    },
                    "invalid entry",
                    {
                        "command": 123,
                        "timestamp": "2026-12-09T10:01:00",
                    },
                    {
                        "command": "open calculator",
                        "timestamp": None,
                    },
                ],
                "session_commands": 3,
            }
        ),
        encoding="utf-8",
    )

    data = analytics._load_data()

    assert data["commands"] == [
        {
            "command": "open youtube",
            "timestamp": "2026-12-09T10:00:00",
        }
    ]


@pytest.mark.parametrize(
    "limit",
    [0, -1, "10", None, True],
)
def test_get_recent_commands_rejects_invalid_limit(
    monkeypatch,
    limit,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T10:00:00",
                }
            ]
        },
    )

    assert analytics.get_recent_commands(limit) == (
        "Invalid limit. Please use a positive integer."
    )


@pytest.mark.parametrize(
    "limit",
    [0, -1, "10", None, True],
)
def test_get_most_used_commands_rejects_invalid_limit(
    monkeypatch,
    limit,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T10:00:00",
                }
            ]
        },
    )

    assert analytics.get_most_used_commands(limit) == (
        "Invalid limit. Please use a positive integer."
    )


def test_get_recent_commands_accepts_positive_limit(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T10:00:00",
                },
                {
                    "command": "open calculator",
                    "timestamp": "2026-12-09T10:01:00",
                },
            ]
        },
    )

    result = analytics.get_recent_commands(1)

    assert "open calculator" in result
    assert "open youtube" not in result


def test_get_most_used_commands_accepts_positive_limit(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T10:00:00",
                },
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T10:01:00",
                },
                {
                    "command": "open calculator",
                    "timestamp": "2026-12-09T10:02:00",
                },
            ]
        },
    )

    result = analytics.get_most_used_commands(1)

    assert "open youtube" in result
    assert "2 times" in result
    assert "open calculator" not in result


def test_get_hourly_usage_trends_groups_commands_by_hour(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T09:10:00",
                },
                {
                    "command": "open calculator",
                    "timestamp": "2026-12-09T09:45:00",
                },
                {
                    "command": "open google",
                    "timestamp": "2026-12-09T14:20:00",
                },
            ]
        },
    )

    result = analytics.get_hourly_usage_trends()

    assert "09:00 - 09:59: 2 commands" in result
    assert "14:00 - 14:59: 1 command" in result


def test_get_hourly_usage_trends_ignores_invalid_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "invalid timestamp",
                }
            ]
        },
    )

    result = analytics.get_hourly_usage_trends()

    assert result == "No hourly usage data available."


def test_get_hourly_usage_trends_handles_midnight_and_late_night(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T00:15:00",
                },
                {
                    "command": "open calculator",
                    "timestamp": "2026-12-09T23:50:00",
                },
            ]
        },
    )

    result = analytics.get_hourly_usage_trends()

    assert "00:00 - 00:59: 1 command" in result
    assert "23:00 - 23:59: 1 command" in result


def test_get_hourly_usage_trends_handles_timezone_aware_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {
                    "command": "open youtube",
                    "timestamp": "2026-12-09T09:10:00+05:30",
                }
            ]
        },
    )

    result = analytics.get_hourly_usage_trends()

    assert "09:00 - 09:59: 1 command" in result
