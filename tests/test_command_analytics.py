import json
from datetime import date, timedelta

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


def test_get_hourly_usage_insights_identifies_most_and_least_active_hours(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T09:10:00"},
                {"timestamp": "2026-12-09T09:20:00"},
                {"timestamp": "2026-12-09T14:10:00"},
                {"timestamp": "2026-12-09T23:10:00"},
                {"timestamp": "2026-12-09T23:20:00"},
                {"timestamp": "2026-12-09T23:30:00"},
            ]
        },
    )

    result = analytics.get_hourly_usage_insights()

    assert "Most Active Hour: 23:00 - 23:59 (3 commands)" in result
    assert "Least Active Hour: 14:00 - 14:59 (1 command)" in result
    assert "Peak Usage: 3 commands" in result


def test_get_hourly_usage_insights_handles_tied_hours(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T08:10:00"},
                {"timestamp": "2026-12-09T08:20:00"},
                {"timestamp": "2026-12-09T09:10:00"},
                {"timestamp": "2026-12-09T09:20:00"},
                {"timestamp": "2026-12-09T12:10:00"},
                {"timestamp": "2026-12-09T13:10:00"},
            ]
        },
    )

    result = analytics.get_hourly_usage_insights()

    assert "08:00 - 08:59" in result
    assert "09:00 - 09:59" in result
    assert "12:00 - 12:59" in result
    assert "13:00 - 13:59" in result


def test_get_hourly_usage_insights_ignores_invalid_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "invalid timestamp"},
                {"timestamp": None},
            ]
        },
    )

    result = analytics.get_hourly_usage_insights()

    assert result == "No hourly usage insights available."


def test_get_analytics_report_includes_hourly_usage_insights(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_hourly_usage_insights",
        lambda: "Hourly insights test result",
    )

    result = analytics.get_analytics_report()

    assert "Hourly Usage Insights:" in result
    assert "Hourly insights test result" in result


def test_time_of_day_usage_analysis_classifies_all_boundaries(
    monkeypatch,
):
    timestamps = [
        "2026-12-09T04:59:00",
        "2026-12-09T05:00:00",
        "2026-12-09T11:59:00",
        "2026-12-09T12:00:00",
        "2026-12-09T16:59:00",
        "2026-12-09T17:00:00",
        "2026-12-09T20:59:00",
        "2026-12-09T21:00:00",
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": timestamp}
                for timestamp in timestamps
            ]
        },
    )

    result = analytics.get_time_of_day_usage_analysis()

    assert "Total Valid Commands: 8" in result
    assert "Morning: 2 commands (25.00%)" in result
    assert "Afternoon: 2 commands (25.00%)" in result
    assert "Evening: 2 commands (25.00%)" in result
    assert "Night: 2 commands (25.00%)" in result


def test_time_of_day_usage_analysis_calculates_percentages(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T08:00:00"},
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-09T13:00:00"},
                {"timestamp": "2026-12-09T18:00:00"},
            ]
        },
    )

    result = analytics.get_time_of_day_usage_analysis()

    assert "Morning: 2 commands (50.00%)" in result
    assert "Afternoon: 1 command (25.00%)" in result
    assert "Evening: 1 command (25.00%)" in result
    assert "Night: 0 commands (0.00%)" in result
    assert "Busiest Period: Morning (2 commands)" in result


def test_time_of_day_usage_analysis_reports_tied_busiest_periods(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T08:00:00"},
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-09T22:00:00"},
                {"timestamp": "2026-12-09T23:00:00"},
            ]
        },
    )

    result = analytics.get_time_of_day_usage_analysis()

    assert "Busiest Period: Morning, Night (2 commands)" in result


def test_time_of_day_usage_analysis_handles_empty_and_invalid_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    assert (
        analytics.get_time_of_day_usage_analysis()
        == "No time-of-day usage data available."
    )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "invalid timestamp"},
                {"timestamp": None},
                {},
                None,
                "invalid record",
            ]
        },
    )

    assert (
        analytics.get_time_of_day_usage_analysis()
        == "No time-of-day usage data available."
    )


def test_time_of_day_usage_analysis_handles_timezone_aware_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T09:30:00+05:30"}
            ]
        },
    )

    result = analytics.get_time_of_day_usage_analysis()

    assert "Morning: 1 command (100.00%)" in result
    assert "Busiest Period: Morning (1 command)" in result


def test_get_analytics_report_includes_time_of_day_usage_analysis(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_time_of_day_usage_analysis",
        lambda: "Time-of-day analysis test result",
    )

    result = analytics.get_analytics_report()

    assert "Time-of-Day Usage Analysis:" in result
    assert "Time-of-day analysis test result" in result


def test_get_command_usage_insights_reports_counts_and_percentages(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open calculator"},
            ]
        },
    )

    result = analytics.get_command_usage_insights()

    assert "Total Recorded Commands: 4" in result
    assert "Unique Commands: 2" in result
    assert "open youtube" in result
    assert "75.0%" in result
    assert "open calculator" in result
    assert "25.0%" in result


def test_get_command_usage_insights_counts_commands_case_insensitively(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "Open YouTube"},
                {"command": "open youtube"},
                {"command": "OPEN YOUTUBE"},
            ]
        },
    )

    result = analytics.get_command_usage_insights()

    assert "Total Recorded Commands: 3" in result
    assert "Unique Commands: 1" in result
    assert "open youtube" in result
    assert "100.0%" in result


def test_get_command_usage_insights_handles_tied_rankings(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open calculator"},
                {"command": "open calculator"},
                {"command": "check battery"},
            ]
        },
    )

    result = analytics.get_command_usage_insights()

    assert "open youtube" in result
    assert "open calculator" in result
    assert "check battery" in result
    assert "40.0%" in result
    assert "20.0%" in result


def test_get_command_usage_insights_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_insights()

    assert result == "No command usage insights available."


def test_get_analytics_report_includes_command_usage_insights(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_insights",
        lambda: "Command usage insights test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Insights:" in result
    assert "Command usage insights test result" in result


def test_get_command_usage_distribution_reports_frequency_and_percentages(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open calculator"},
                {"command": "open calculator"},
                {"command": "check battery"},
                {"command": "check wifi"},
                {"command": "increase volume"},
            ]
        },
    )

    result = analytics.get_command_usage_distribution()

    assert "Unique Commands Analyzed: 5" in result
    assert "Commands Used Once: 3 (60.0%)" in result
    assert "Commands Used Twice: 1 (20.0%)" in result
    assert "Commands Used 3+ Times: 1 (20.0%)" in result


def test_get_command_usage_distribution_counts_case_insensitively(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "Open YouTube"},
                {"command": "open youtube"},
                {"command": "OPEN YOUTUBE"},
                {"command": "Open Calculator"},
            ]
        },
    )

    result = analytics.get_command_usage_distribution()

    assert "Unique Commands Analyzed: 2" in result
    assert "Commands Used Once: 1 (50.0%)" in result
    assert "Commands Used 3+ Times: 1 (50.0%)" in result


def test_get_command_usage_distribution_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_distribution()

    assert result == "No command usage distribution available."


def test_get_analytics_report_includes_command_usage_distribution(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_distribution",
        lambda: "Command usage distribution test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Distribution:" in result
    assert "Command usage distribution test result" in result


def test_get_command_usage_diversity_reports_diversity_and_usage_share(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open calculator"},
                {"command": "open calculator"},
                {"command": "check battery"},
                {"command": "check wifi"},
                {"command": "increase volume"},
            ]
        },
    )

    result = analytics.get_command_usage_diversity()

    assert "Total Recorded Commands: 8" in result
    assert "Unique Commands: 5" in result
    assert "Command Diversity: 62.5%" in result
    assert "Most Used Command(s): open youtube" in result
    assert "Most Used Command Share: 37.5%" in result
    assert "Usage Pattern: Diverse" in result


def test_get_command_usage_diversity_marks_fifty_percent_as_concentrated(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open youtube"},
                {"command": "open calculator"},
                {"command": "open calculator"},
            ]
        },
    )

    result = analytics.get_command_usage_diversity()

    assert "Command Diversity: 50.0%" in result
    assert "Most Used Command Share: 50.0%" in result
    assert "Usage Pattern: Concentrated" in result


def test_get_command_usage_diversity_groups_case_insensitively(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "Open YouTube"},
                {"command": "open youtube"},
                {"command": "OPEN YOUTUBE"},
                {"command": "Open Calculator"},
            ]
        },
    )

    result = analytics.get_command_usage_diversity()

    assert "Unique Commands: 2" in result
    assert "Command Diversity: 50.0%" in result
    assert "Most Used Command(s): open youtube" in result
    assert "Most Used Command Share: 75.0%" in result
    assert "Usage Pattern: Concentrated" in result


def test_get_command_usage_diversity_handles_tied_most_used_commands(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"command": "open youtube"},
                {"command": "open calculator"},
                {"command": "check battery"},
            ]
        },
    )

    result = analytics.get_command_usage_diversity()

    assert (
        "Most Used Command(s): "
        "check battery, open calculator, open youtube"
    ) in result
    assert "Most Used Command Share: 33.3%" in result
    assert "Usage Pattern: Diverse" in result


def test_get_command_usage_diversity_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_diversity()

    assert result == "No command usage diversity available."


def test_get_analytics_report_includes_command_usage_diversity(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_diversity",
        lambda: "Command usage diversity test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Diversity:" in result
    assert "Command usage diversity test result" in result


def test_get_command_usage_consistency_calculates_daily_activity(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "2026-12-08T10:00:00"},
                {"timestamp": "2026-12-08T11:00:00"},
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-09T10:00:00"},
                {"timestamp": "2026-12-10T09:00:00"},
            ]
        },
    )

    result = analytics.get_command_usage_consistency()

    assert "Total Recorded Commands: 6" in result
    assert "Active Days: 3" in result
    assert "Average Commands per Active Day: 2.0" in result
    assert "Most Active Day(s): 2026-12-08" in result
    assert "Most Active Day Usage: 3 commands" in result


def test_get_command_usage_consistency_handles_tied_active_days(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "2026-12-09T10:00:00"},
                {"timestamp": "2026-12-08T10:00:00"},
            ]
        },
    )

    result = analytics.get_command_usage_consistency()

    assert (
        "Most Active Day(s): 2026-12-08, 2026-12-09"
    ) in result
    assert "Most Active Day Usage: 2 commands" in result


def test_get_command_usage_consistency_ignores_invalid_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "invalid timestamp"},
                {"timestamp": None},
                {},
                None,
                "invalid entry",
            ]
        },
    )

    result = analytics.get_command_usage_consistency()

    assert "Total Recorded Commands: 1" in result
    assert "Active Days: 1" in result
    assert "Most Active Day(s): 2026-12-08" in result


def test_get_command_usage_consistency_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_consistency()

    assert result == "No command usage consistency data available."


def test_get_command_usage_consistency_handles_timezone_aware_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T23:30:00+05:30"},
                {"timestamp": "2026-12-08T23:45:00+05:30"},
                {"timestamp": "2026-12-09T00:15:00+05:30"},
            ]
        },
    )

    result = analytics.get_command_usage_consistency()

    assert "Total Recorded Commands: 3" in result
    assert "Active Days: 2" in result
    assert "Average Commands per Active Day: 1.5" in result
    assert (
        "Most Active Day(s): 2026-12-08"
    ) in result


def test_get_analytics_report_includes_command_usage_consistency(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_consistency",
        lambda: "Command usage consistency test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Consistency:" in result
    assert "Command usage consistency test result" in result


def test_get_command_usage_stability_reports_stable_usage(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "2026-12-08T10:00:00"},
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-09T10:00:00"},
                {"timestamp": "2026-12-10T09:00:00"},
                {"timestamp": "2026-12-10T10:00:00"},
            ]
        },
    )

    result = analytics.get_command_usage_stability()

    assert "Total Calendar Days: 3" in result
    assert "Average Daily Commands: 2.00" in result
    assert "Usage Variation: 0.00%" in result
    assert "Stability Score: 100.00%" in result
    assert "Stability Classification: Stable" in result


def test_get_command_usage_stability_reports_moderate_usage(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "2026-12-08T10:00:00"},
                {"timestamp": "2026-12-09T09:00:00"},
                {"timestamp": "2026-12-09T10:00:00"},
                {"timestamp": "2026-12-09T11:00:00"},
                {"timestamp": "2026-12-09T12:00:00"},
            ]
        },
    )

    result = analytics.get_command_usage_stability()

    assert "Usage Variation: 33.33%" in result
    assert "Stability Score: 66.67%" in result
    assert "Stability Classification: Moderate" in result


def test_get_command_usage_stability_reports_unstable_usage(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                *[
                    {"timestamp": "2026-12-09T09:00:00"}
                    for _ in range(5)
                ],
            ]
        },
    )

    result = analytics.get_command_usage_stability()

    assert "Usage Variation: 66.67%" in result
    assert "Stability Score: 33.33%" in result
    assert "Stability Classification: Unstable" in result


def test_get_command_usage_stability_includes_inactive_days(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "2026-12-08T10:00:00"},
                {"timestamp": "2026-12-10T09:00:00"},
                {"timestamp": "2026-12-10T10:00:00"},
            ]
        },
    )

    result = analytics.get_command_usage_stability()

    assert "Total Calendar Days: 3" in result
    assert "Average Daily Commands: 1.33" in result
    assert "Lowest Activity Day(s): 2026-12-09 (0 commands)" in result


def test_get_command_usage_stability_ignores_invalid_timestamps(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-08T09:00:00"},
                {"timestamp": "invalid timestamp"},
                {"timestamp": None},
                {},
                None,
                "invalid entry",
            ]
        },
    )

    result = analytics.get_command_usage_stability()

    assert "Total Calendar Days: 1" in result
    assert "Stability Classification: Stable" in result
    assert "Highest Activity Day(s): 2026-12-08 (1 commands)" in result


def test_get_command_usage_stability_handles_empty_history(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_stability()

    assert result == "No command usage stability data available."


def test_get_analytics_report_includes_command_usage_stability(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_stability",
        lambda: "Command usage stability test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Stability:" in result
    assert "Command usage stability test result" in result


def test_command_usage_prediction_handles_empty_history(monkeypatch):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_prediction()

    assert "Insufficient command history" in result
    assert "7 calendar days" in result


def test_command_usage_prediction_rejects_insufficient_history(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(6)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Available: 6 calendar days" in result
    assert "required: 7" in result


def test_command_usage_prediction_uses_latest_seven_day_average(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(7)
        for _ in range(offset + 1)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Prediction Method: Latest 7-day average" in result
    assert "Historical Calendar Days: 7" in result
    assert "2026-12-08: 4.00 commands" in result
    assert "Total Predicted Commands: 28.00" in result
    assert "Average Predicted Daily Usage: 4.00" in result


def test_command_usage_prediction_uses_weekday_averages(
    monkeypatch,
):
    start = date(2026, 11, 30)
    commands = []

    for offset in range(14):
        current_day = start + timedelta(days=offset)

        # Leave the second Monday inactive to verify zero-day handling.
        if current_day == date(2026, 12, 7):
            continue

        for _ in range(current_day.weekday() + 1):
            commands.append(
                {
                    "timestamp": (
                        current_day.isoformat()
                        + "T09:00:00"
                    )
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert (
        "Prediction Method: Historical weekday averages"
        in result
    )
    assert "Historical Calendar Days: 14" in result
    assert "2026-12-14: 0.50 commands" in result
    assert "2026-12-15: 2.00 commands" in result
    assert "2026-12-20: 7.00 commands" in result


def test_command_usage_prediction_ignores_invalid_timestamps(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(7)
    ]

    commands.extend(
        [
            {"timestamp": "invalid timestamp"},
            {"timestamp": None},
            {},
            None,
            "invalid entry",
        ]
    )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Historical Calendar Days: 7" in result
    assert "2026-12-08: 1.00 commands" in result


def test_command_usage_prediction_reports_all_tied_days(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(7)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Expected Busiest Day(s):" in result
    assert "Expected Quietest Day(s):" in result
    assert result.count("1.00 commands") >= 9


def test_get_analytics_report_includes_command_usage_prediction(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_prediction",
        lambda: "Command usage prediction test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Prediction:" in result
    assert "Command usage prediction test result" in result


def test_command_usage_anomalies_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_anomalies()

    assert result == (
        "No command usage anomaly data available."
    )


def test_command_usage_anomalies_requires_seven_days(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(3)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_anomalies()

    assert "Insufficient history" in result
    assert "Available Calendar Days: 3" in result
    assert "Required Calendar Days: 7" in result


def test_command_usage_anomalies_detects_spike(
    monkeypatch,
):
    start = date(2026, 12, 1)
    commands = []

    for offset in range(7):
        daily_count = 10 if offset == 6 else 1

        for _ in range(daily_count):
            commands.append(
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_anomalies()

    assert "Anomalies Detected: 1" in result
    assert "2026-12-07: Spike (10 commands)" in result
    assert "Unusual usage patterns detected." in result


def test_command_usage_anomalies_detects_drop(
    monkeypatch,
):
    start = date(2026, 12, 1)
    commands = []

    for offset in range(7):
        daily_count = 0 if offset == 3 else 10

        for _ in range(daily_count):
            commands.append(
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_anomalies()

    assert "Anomalies Detected: 1" in result
    assert "2026-12-04: Drop (0 commands)" in result


def test_command_usage_anomalies_handles_zero_variation(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(7)
        for _ in range(2)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_anomalies()

    assert "Anomalies Detected: 0" in result
    assert "No unusual variation detected." in result


def test_command_usage_anomalies_ignores_invalid_timestamps(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(7)
    ]

    commands.extend(
        [
            {"timestamp": "invalid timestamp"},
            {"timestamp": None},
            {},
            None,
            "invalid entry",
        ]
    )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_anomalies()

    assert "Historical Calendar Days: 7" in result
    assert "Anomalies Detected: 0" in result


def test_get_analytics_report_includes_command_usage_anomalies(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_anomalies",
        lambda: "Command usage anomalies test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Anomalies:" in result
    assert "Command usage anomalies test result" in result


def test_get_command_usage_trend_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_usage_trend()

    assert "No command usage trend data available." in result


def test_get_command_usage_trend_requires_fourteen_days(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(13)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_trend()

    assert "Insufficient history" in result
    assert "Available Calendar Days: 13" in result
    assert "Required Calendar Days: 14" in result


def test_get_command_usage_trend_increases(
    monkeypatch,
):
    start = date(2026, 12, 1)
    commands = []

    for offset in range(14):
        daily_count = 1 if offset < 7 else 2

        for _ in range(daily_count):
            commands.append(
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_trend()

    assert "Historical Calendar Days: 14" in result
    assert "First Period Days: 7" in result
    assert "Second Period Days: 7" in result
    assert "First Period Average: 1.00 commands" in result
    assert "Second Period Average: 2.00 commands" in result
    assert "Usage Percentage Change: 100.00%" in result
    assert "Usage Trend: Increasing" in result


def test_get_command_usage_trend_decreases(
    monkeypatch,
):
    start = date(2026, 12, 1)
    commands = []

    for offset in range(14):
        daily_count = 2 if offset < 7 else 1

        for _ in range(daily_count):
            commands.append(
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_trend()

    assert "Usage Percentage Change: -50.00%" in result
    assert "Usage Trend: Decreasing" in result


def test_get_command_usage_trend_is_stable(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(14)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_trend()

    assert "Usage Percentage Change: 0.00%" in result
    assert "Usage Trend: Stable" in result


def test_get_command_usage_trend_ignores_invalid_timestamps(
    monkeypatch,
):
    start = date(2026, 12, 1)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00"
        }
        for offset in range(14)
    ]

    commands.extend(
        [
            {"timestamp": "invalid timestamp"},
            {"timestamp": None},
            {},
            None,
            "invalid entry",
        ]
    )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_trend()

    assert "Historical Calendar Days: 14" in result
    assert "Usage Trend: Stable" in result


def test_get_analytics_report_includes_command_usage_trend(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_usage_trend",
        lambda: "Command usage trend test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Usage Trend:" in result
    assert "Command usage trend test result" in result


def test_prediction_trend_reports_increasing_usage(monkeypatch):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        count = 1 if offset < 7 else 2
        commands.extend(
            [
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            ] * count
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Usage Trend: Increasing" in result
    assert "Usage Trend Change: +100.00%" in result


def test_prediction_trend_reports_decreasing_usage(monkeypatch):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        count = 2 if offset < 7 else 1
        commands.extend(
            [
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            ] * count
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Usage Trend: Decreasing" in result
    assert "Usage Trend Change: -50.00%" in result


def test_prediction_trend_reports_stable_usage(monkeypatch):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        commands.extend(
            [
                {
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00"
                }
            ] * 2
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Usage Trend: Stable" in result
    assert "Usage Trend Change: +0.00%" in result


def test_prediction_trend_reports_insufficient_history(monkeypatch):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(7):
        commands.append(
            {
                "timestamp": (
                    start + timedelta(days=offset)
                ).isoformat() + "T09:00:00"
            }
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_usage_prediction()

    assert "Usage Trend: Insufficient history" in result
    assert "14 calendar days required" in result


def test_command_frequency_anomalies_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "No command frequency change data available." in result


def test_command_frequency_anomalies_requires_fourteen_days(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = [
        {
            "command": "open youtube",
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in range(7)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "Insufficient history" in result
    assert "14 calendar days required" in result


def test_command_frequency_anomalies_detects_new_command(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(7):
        commands.append(
            {
                "command": "open google",
                "timestamp": (
                    start + timedelta(days=offset)
                ).isoformat() + "T09:00:00",
            }
        )

    for offset in range(7, 14):
        commands.append(
            {
                "command": "open youtube",
                "timestamp": (
                    start + timedelta(days=offset)
                ).isoformat() + "T09:00:00",
            }
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "open youtube" in result
    assert "New" in result


def test_command_frequency_anomalies_detects_increase(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        count = 1 if offset < 7 else 2

        commands.extend(
            [
                {
                    "command": "open youtube",
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00",
                }
            ] * count
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "open youtube" in result
    assert "Increasing" in result
    assert "+100.00%" in result


def test_command_frequency_anomalies_detects_decrease(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        count = 2 if offset < 7 else 1

        commands.extend(
            [
                {
                    "command": "open youtube",
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00",
                }
            ] * count
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "open youtube" in result
    assert "Decreasing" in result
    assert "-50.00%" in result


def test_command_frequency_anomalies_normalizes_command_case(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = []

    for offset in range(14):
        command = (
            "Open YouTube"
            if offset < 7
            else "open youtube"
        )
        count = 1 if offset < 7 else 2

        commands.extend(
            [
                {
                    "command": command,
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00",
                }
            ] * count
        )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "open youtube: Increasing" in result
    assert "+100.00%" in result
    assert "Open YouTube:" not in result


def test_command_frequency_anomalies_ignores_invalid_timestamps(
    monkeypatch,
):
    start = date(2026, 11, 1)
    commands = [
        {
            "command": "open youtube",
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in range(14)
    ]

    commands.append(
        {
            "command": "open google",
            "timestamp": "not-a-valid-timestamp",
        }
    )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_frequency_anomalies()

    assert "open google" not in result
    assert "Previous Period Commands: 7" in result
    assert "Recent Period Commands: 7" in result
    assert "Frequency Changes Detected: 0" in result
    assert "No unusual command frequency changes detected." in result


def test_get_analytics_report_includes_command_frequency_anomalies(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_frequency_anomalies",
        lambda: "Command frequency changes test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Frequency Changes:" in result
    assert "Command frequency changes test result" in result


# V135: Weekday Usage Distribution Tests

def test_get_weekday_usage_distribution_counts_and_percentages(
    monkeypatch,
):
    commands = []

    daily_counts = {
        0: 2,
        2: 1,
        4: 3,
    }

    start = date(2026, 12, 7)  # Monday

    for offset, count in daily_counts.items():
        for _ in range(count):
            commands.append(
                {
                    "command": "open youtube",
                    "timestamp": (
                        start + timedelta(days=offset)
                    ).isoformat() + "T09:00:00",
                }
            )

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_usage_distribution()

    assert "Total Valid Commands: 6" in result
    assert "Historical Calendar Days: 5" in result
    assert "Monday: 2 commands (33.33%), 1 occurrences, 2.00 average commands" in result
    assert "Wednesday: 1 command (16.67%), 1 occurrences, 1.00 average commands" in result
    assert "Friday: 3 commands (50.00%), 1 occurrences, 3.00 average commands" in result
    assert "Busiest Weekday(s): Friday" in result
    assert "Quietest Weekday(s): Tuesday, Thursday" in result


def test_get_weekday_usage_distribution_counts_inactive_calendar_days(
    monkeypatch,
):
    start = date(2026, 12, 7)  # Monday

    commands = [
        {
            "command": "open youtube",
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in (0, 1, 7)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_usage_distribution()

    assert "Historical Calendar Days: 8" in result
    assert "Monday: 2 commands (66.67%), 2 occurrences, 1.00 average commands" in result
    assert "Tuesday: 1 command (33.33%), 1 occurrences, 1.00 average commands" in result
    assert "Wednesday: 0 commands (0.00%), 1 occurrences, 0.00 average commands" in result


def test_get_weekday_usage_distribution_handles_tied_weekdays(
    monkeypatch,
):
    start = date(2026, 12, 7)

    commands = [
        {
            "command": "open youtube",
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in range(7)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_usage_distribution()

    assert "Busiest Weekday(s): Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday" in result
    assert "Quietest Weekday(s): Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday" in result


def test_get_weekday_usage_distribution_handles_empty_and_invalid_history(
    monkeypatch,
):
    commands = [
        None,
        "invalid record",
        {},
        {"command": "open youtube", "timestamp": "invalid"},
        {"command": "open google", "timestamp": None},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_usage_distribution()

    assert result == "No weekday usage distribution data available."


def test_get_weekday_usage_distribution_uses_recorded_timezone_date(
    monkeypatch,
):
    commands = [
        {
            "command": "open youtube",
            "timestamp": "2026-12-07T00:30:00+05:30",
        }
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_usage_distribution()

    assert "Monday: 1 command (100.00%), 1 occurrences, 1.00 average commands" in result
    assert "Busiest Weekday(s): Monday" in result


def test_get_weekday_hour_usage_heatmap_counts_weekday_hour_slots(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-07T09:00:00"},
        {"timestamp": "2026-12-07T09:30:00"},
        {"timestamp": "2026-12-08T14:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap()

    assert "Total Valid Commands: 3" in result
    assert "Active Time Slots: 2" in result
    assert "Monday: " in result
    assert "09:00=2 (66.67%)" in result
    assert "Tuesday: " in result
    assert "14:00=1 (33.33%)" in result
    assert "Busiest Slot(s): Monday 09:00 (2 commands)" in result


def test_get_weekday_hour_usage_heatmap_includes_all_168_slots(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-07T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap()

    assert "Weekly Time Slots Analyzed: 168" in result
    assert "Active Time Slots: 1" in result
    assert "Activity Score: 0.60%" in result
    assert result.count(":00=") == 168
    assert "Quietest Slot(s):" in result
    assert "Tuesday 00:00" in result


def test_get_weekday_hour_usage_heatmap_handles_busiest_and_quietest_ties(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-07T09:00:00"},
        {"timestamp": "2026-12-07T09:15:00"},
        {"timestamp": "2026-12-08T10:00:00"},
        {"timestamp": "2026-12-08T10:15:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap()

    assert "Busiest Slot(s): Monday 09:00, Tuesday 10:00" in result
    assert "Quietest Slot(s):" in result
    assert result.count("0 commands)") == 1


@pytest.mark.parametrize(
    "commands",
    [
        [],
        [
            {"timestamp": "invalid"},
            {"timestamp": None},
            {},
            None,
            "invalid record",
        ],
    ],
)
def test_get_weekday_hour_usage_heatmap_handles_empty_or_invalid_history(
    monkeypatch,
    commands,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap()

    assert result == (
        "No weekday-hour usage heatmap data available."
    )


def test_get_weekday_hour_usage_heatmap_uses_recorded_timezone(
    monkeypatch,
):
    commands = [
        {
            "timestamp": "2026-12-07T00:30:00+05:30",
        }
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap()

    assert "Monday: " in result
    assert "00:00=1 (100.00%)" in result
    assert "Busiest Slot(s): Monday 00:00 (1 commands)" in result



def test_get_weekday_hour_usage_heatmap_data_returns_structured_slots(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-07T09:00:00"},
        {"timestamp": "2026-12-07T09:30:00"},
        {"timestamp": "2026-12-08T14:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap_data()

    assert result["total_commands"] == 3
    assert result["active_slots"] == 2
    assert result["slots"][0]["weekday"] == "Monday"
    assert result["slots"][0]["hours"][9] == {
        "hour": 9,
        "count": 2,
        "percentage": 66.67,
    }
    assert result["slots"][1]["hours"][14] == {
        "hour": 14,
        "count": 1,
        "percentage": 33.33,
    }


def test_get_weekday_hour_usage_heatmap_data_includes_all_168_slots(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-07T09:00:00"},
            ]
        },
    )

    result = analytics.get_weekday_hour_usage_heatmap_data()

    assert len(result["weekdays"]) == 7
    assert result["hours"] == list(range(24))
    assert len(result["slots"]) == 7
    assert sum(len(day["hours"]) for day in result["slots"]) == 168
    assert result["activity_score"] == 0.6


def test_get_weekday_hour_usage_heatmap_data_identifies_busiest_and_quietest(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-07T09:00:00"},
                {"timestamp": "2026-12-07T09:15:00"},
                {"timestamp": "2026-12-08T10:00:00"},
            ]
        },
    )

    result = analytics.get_weekday_hour_usage_heatmap_data()

    assert result["busiest_slots"] == [
        {
            "weekday": "Monday",
            "hour": 9,
            "count": 2,
        }
    ]
    assert result["quietest_slots"]
    assert all(
        slot["count"] == 0
        for slot in result["quietest_slots"]
    )


def test_get_weekday_hour_usage_heatmap_data_uses_recorded_timezone(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {
            "commands": [
                {"timestamp": "2026-12-07T00:30:00+05:30"},
            ]
        },
    )

    result = analytics.get_weekday_hour_usage_heatmap_data()

    assert result["slots"][0]["hours"][0]["count"] == 1
    assert result["slots"][0]["hours"][0]["percentage"] == 100.0
    assert result["busiest_slots"][0]["hour"] == 0


@pytest.mark.parametrize(
    "commands",
    [
        [],
        [
            {"timestamp": "invalid"},
            {"timestamp": None},
            {},
            None,
            "invalid record",
        ],
        None,
        "invalid commands",
    ],
)
def test_get_weekday_hour_usage_heatmap_data_handles_empty_or_invalid_history(
    monkeypatch,
    commands,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_hour_usage_heatmap_data()

    assert result["total_commands"] == 0
    assert result["active_slots"] == 0
    assert result["activity_score"] == 0.0
    assert len(result["slots"]) == 7
    assert sum(len(day["hours"]) for day in result["slots"]) == 168
    assert result["busiest_slots"] == []
    assert result["quietest_slots"] == []


def test_get_analytics_report_includes_weekday_hour_usage_heatmap(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_weekday_hour_usage_heatmap",
        lambda: "Weekday-hour heatmap test result",
    )

    result = analytics.get_analytics_report()

    assert "Weekday-Hour Usage Heatmap:" in result
    assert "Weekday-hour heatmap test result" in result


def test_get_analytics_report_includes_weekday_usage_distribution(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_weekday_usage_distribution",
        lambda: "Weekday distribution test result",
    )

    result = analytics.get_analytics_report()

    assert "Weekday Usage Distribution:" in result
    assert "Weekday distribution test result" in result


def test_get_weekday_weekend_usage_comparison_counts_and_percentages(
    monkeypatch,
):
    start = date(2026, 12, 7)

    daily_counts = {0: 2, 4: 1, 5: 3, 6: 2}
    commands = []

    for offset, count in daily_counts.items():
        for _ in range(count):
            commands.append({
                "timestamp": (
                    start + timedelta(days=offset)
                ).isoformat() + "T09:00:00",
            })

    monkeypatch.setattr(
        analytics, "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_weekend_usage_comparison()

    assert "Total Valid Commands: 8" in result
    assert "Weekday Commands: 3" in result
    assert "Weekend Commands: 5" in result
    assert "Weekday Activity Share: 37.50%" in result
    assert "Weekend Activity Share: 62.50%" in result
    assert "More Active Group: Weekend" in result


def test_get_weekday_weekend_usage_comparison_counts_inactive_days(
    monkeypatch,
):
    start = date(2026, 12, 7)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in (0, 5, 7)
    ]

    monkeypatch.setattr(
        analytics, "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_weekend_usage_comparison()

    assert "Historical Calendar Days: 8" in result
    assert "Weekday Calendar Days: 6" in result
    assert "Weekend Calendar Days: 2" in result
    assert "Weekday Average: 0.33 commands/day" in result
    assert "Weekend Average: 0.50 commands/day" in result
    assert "More Active Group: Weekend" in result


def test_get_weekday_weekend_usage_comparison_handles_tied_groups(
    monkeypatch,
):
    start = date(2026, 12, 7)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in range(7)
    ]

    monkeypatch.setattr(
        analytics, "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_weekend_usage_comparison()

    assert "Weekday Commands: 5" in result
    assert "Weekend Commands: 2" in result
    assert "Weekday Average: 1.00 commands/day" in result
    assert "Weekend Average: 1.00 commands/day" in result
    assert "More Active Group: Tie" in result


@pytest.mark.parametrize(
    "commands",
    [
        [],
        [
            None,
            "invalid record",
            {},
            {"timestamp": "invalid"},
            {"timestamp": None},
        ],
    ],
)
def test_get_weekday_weekend_usage_comparison_handles_empty_or_invalid_history(
    monkeypatch,
    commands,
):
    monkeypatch.setattr(
        analytics, "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_weekend_usage_comparison()

    assert result == (
        "No weekday-weekend usage comparison data available."
    )


def test_get_weekday_weekend_usage_comparison_uses_recorded_timezone(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-12T00:30:00+05:30"}
    ]

    monkeypatch.setattr(
        analytics, "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekday_weekend_usage_comparison()

    assert "Weekend Commands: 1" in result
    assert "Saturday" in result
    assert "Weekend Activity Share: 100.00%" in result


def test_get_analytics_report_includes_weekday_weekend_comparison(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_weekday_weekend_usage_comparison",
        lambda: "Weekday-weekend comparison test result",
    )

    result = analytics.get_analytics_report()

    assert "Weekday vs Weekend Usage Comparison:" in result
    assert "Weekday-weekend comparison test result" in result


def test_get_command_activity_streak_analysis_calculates_streaks(
    monkeypatch,
):
    start = date(2026, 12, 7)

    daily_counts = {
        0: 2,
        1: 1,
        3: 1,
        4: 2,
        5: 1,
        8: 1,
    }

    commands = []

    for offset, count in daily_counts.items():
        for _ in range(count):
            commands.append({
                "timestamp": (
                    start + timedelta(days=offset)
                ).isoformat() + "T09:00:00",
            })

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_streak_analysis()

    assert "Total Valid Commands: 8" in result
    assert "Total Active Days: 6" in result
    assert "Total Inactive Days: 3" in result
    assert "Longest Active-Day Streak: 3 days" in result
    assert "Current Active-Day Streak: 1 days" in result
    assert "Longest Inactive-Day Gap: 2 days" in result
    assert "Average Commands per Active Day: 1.33" in result


def test_get_command_activity_streak_analysis_handles_tied_streaks(
    monkeypatch,
):
    start = date(2026, 12, 7)

    commands = [
        {
            "timestamp": (
                start + timedelta(days=offset)
            ).isoformat() + "T09:00:00",
        }
        for offset in (0, 1, 4, 5)
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_streak_analysis()

    assert "Longest Active-Day Streak: 2 days" in result
    assert "Current Active-Day Streak: 2 days" in result
    assert "Longest Inactive-Day Gap: 2 days" in result


@pytest.mark.parametrize(
    "commands",
    [
        [],
        [
            None,
            "invalid record",
            {},
            {"timestamp": "invalid"},
            {"timestamp": None},
        ],
    ],
)
def test_get_command_activity_streak_analysis_handles_empty_or_invalid_history(
    monkeypatch,
    commands,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_streak_analysis()

    assert result == (
        "No command activity streak data available."
    )


def test_get_command_activity_streak_analysis_uses_recorded_timezone(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-11T23:30:00+05:30"},
        {"timestamp": "2026-12-12T00:30:00+05:30"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_streak_analysis()

    assert "Total Active Days: 2" in result
    assert "Longest Active-Day Streak: 2 days" in result
    assert "Current Active-Day Streak: 2 days" in result


def test_get_analytics_report_includes_command_activity_streak_analysis(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_activity_streak_analysis",
        lambda: "Command activity streak test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Activity Streak Analysis:" in result
    assert "Command activity streak test result" in result


def test_get_command_activity_calendar_displays_daily_counts(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-01T09:00:00"},
        {"timestamp": "2026-12-01T10:00:00"},
        {"timestamp": "2026-12-03T09:00:00"},
        {"timestamp": "2026-12-03T10:00:00"},
        {"timestamp": "2026-12-03T11:00:00"},
        {"timestamp": "2026-12-31T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_calendar()

    assert "December 2026" in result
    assert "Mon" in result and "Sun" in result
    assert "01:2" in result
    assert "03:3*" in result
    assert "31:1" in result
    assert "Total Commands: 6" in result
    assert "Active Days: 3" in result
    assert "2026-12-03" in result


def test_get_command_activity_calendar_handles_multiple_months(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-11-30T09:00:00"},
        {"timestamp": "2026-12-01T09:00:00"},
        {"timestamp": "2027-01-02T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_calendar()

    assert "November 2026" in result
    assert "December 2026" in result
    assert "January 2027" in result
    assert result.index("November 2026") < result.index("December 2026")
    assert result.index("December 2026") < result.index("January 2027")


def test_get_command_activity_calendar_handles_leap_year(
    monkeypatch,
):
    commands = [
        {"timestamp": "2024-02-29T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_calendar()

    assert "February 2024" in result
    assert "29:1*" in result
    assert "Active Days: 1" in result


@pytest.mark.parametrize(
    "commands",
    [
        [],
        [
            None,
            "invalid record",
            {},
            {"timestamp": "invalid"},
            {"timestamp": None},
        ],
    ],
)
def test_get_command_activity_calendar_handles_empty_or_invalid_history(
    monkeypatch,
    commands,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_calendar()

    assert result == "No command activity calendar data available."


def test_get_analytics_report_includes_command_activity_calendar(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_command_activity_calendar",
        lambda: "Command activity calendar test result",
    )

    result = analytics.get_analytics_report()

    assert "Command Activity Calendar:" in result
    assert "Command activity calendar test result" in result


def test_get_command_activity_calendar_marks_all_tied_busiest_days(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-05T09:00:00"},
        {"timestamp": "2026-12-05T10:00:00"},
        {"timestamp": "2026-12-10T09:00:00"},
        {"timestamp": "2026-12-10T10:00:00"},
        {"timestamp": "2026-12-15T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_command_activity_calendar()

    assert "05:2*" in result
    assert "10:2*" in result
    assert "15:1*" not in result
    assert "Busiest Day Count: 2" in result


def test_get_weekly_monthly_activity_comparison_reports_period_totals(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-11-23T09:00:00"},
        {"timestamp": "2026-11-24T09:00:00"},
        {"timestamp": "2026-11-30T09:00:00"},
        {"timestamp": "2026-12-01T09:00:00"},
        {"timestamp": "2026-12-02T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekly_monthly_activity_comparison()

    assert "Weekly Activity Comparison:" in result
    assert "Previous Week Commands: 2" in result
    assert "Latest Week Commands: 3" in result
    assert "Weekly Percentage Change: 50.00%" in result
    assert "Weekly Trend: Increasing" in result

    assert "Monthly Activity Comparison:" in result
    assert "Previous Month Commands: 3" in result
    assert "Latest Month Commands: 2" in result
    assert "Monthly Percentage Change: -33.33%" in result
    assert "Monthly Trend: Decreasing" in result


def test_get_weekly_monthly_activity_comparison_handles_empty_history(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": []},
    )

    result = analytics.get_weekly_monthly_activity_comparison()

    assert "No command activity comparison data available." in result


def test_get_weekly_monthly_activity_comparison_requires_two_periods(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-12-08T09:00:00"},
        {"timestamp": "2026-12-09T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekly_monthly_activity_comparison()

    assert "Insufficient history" in result
    assert "Weekly comparison requires at least 2 calendar weeks." in result
    assert "Monthly comparison requires at least 2 calendar months." in result


def test_get_weekly_monthly_activity_comparison_handles_zero_baselines(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-01-05T09:00:00"},
        {"timestamp": "2026-03-02T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekly_monthly_activity_comparison()

    assert "Previous Week Commands: 0" in result
    assert "Latest Week Commands: 1" in result
    assert "Weekly Percentage Change: N/A (zero baseline)" in result
    assert "Weekly Trend: Increasing" in result

    assert "Previous Month Commands: 0" in result
    assert "Latest Month Commands: 1" in result
    assert "Monthly Percentage Change: N/A (zero baseline)" in result
    assert "Monthly Trend: Increasing" in result


def test_get_analytics_report_includes_weekly_monthly_comparison(
    monkeypatch,
):
    monkeypatch.setattr(
        analytics,
        "get_weekly_monthly_activity_comparison",
        lambda: "Weekly monthly comparison test result",
    )

    result = analytics.get_analytics_report()

    assert "Weekly and Monthly Activity Comparison:" in result
    assert "Weekly monthly comparison test result" in result


def test_get_weekly_monthly_activity_comparison_classifies_stable_usage(
    monkeypatch,
):
    commands = [
        {"timestamp": "2026-10-26T09:00:00"},
        {"timestamp": "2026-11-02T09:00:00"},
    ]

    monkeypatch.setattr(
        analytics,
        "_load_data",
        lambda: {"commands": commands},
    )

    result = analytics.get_weekly_monthly_activity_comparison()

    assert "Weekly Percentage Change: 0.00%" in result
    assert "Weekly Trend: Stable" in result
    assert "Monthly Percentage Change: 0.00%" in result
    assert "Monthly Trend: Stable" in result
