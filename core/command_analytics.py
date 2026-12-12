import json
import calendar
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from statistics import pstdev

from core.logger import redact_sensitive_text


DATA_DIR = Path("data")
ANALYTICS_FILE = DATA_DIR / "command_analytics.json"


def _load_data():
    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not ANALYTICS_FILE.exists():
        return {
            "total_commands": 0,
            "commands": [],
            "session_commands": 0,
            "session_started": datetime.now().isoformat(
                timespec="seconds"
            ),
        }

    try:
        with ANALYTICS_FILE.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError

        total_commands = data.get("total_commands")
        if (
            not isinstance(total_commands, int)
            or isinstance(total_commands, bool)
            or total_commands < 0
        ):
            total_commands = 0

        session_commands = data.get("session_commands")
        if (
            not isinstance(session_commands, int)
            or isinstance(session_commands, bool)
            or session_commands < 0
        ):
            session_commands = 0

        raw_commands = data.get("commands")
        if not isinstance(raw_commands, list):
            raw_commands = []

        valid_commands = []

        for item in raw_commands:
            if not isinstance(item, dict):
                continue

            command = item.get("command")
            timestamp = item.get("timestamp")

            if (
                isinstance(command, str)
                and command.strip()
                and isinstance(timestamp, str)
                and timestamp.strip()
            ):
                valid_commands.append(
                    {
                        "command": command,
                        "timestamp": timestamp,
                    }
                )

        session_started = data.get("session_started")
        if (
            not isinstance(session_started, str)
            or not session_started.strip()
        ):
            session_started = datetime.now().isoformat(
                timespec="seconds"
            )

        data["total_commands"] = total_commands
        data["session_commands"] = session_commands
        data["commands"] = valid_commands
        data["session_started"] = session_started

        return data

    except (
        json.JSONDecodeError,
        OSError,
        ValueError,
    ):
        return {
            "total_commands": 0,
            "commands": [],
            "session_commands": 0,
            "session_started": datetime.now().isoformat(
                timespec="seconds"
            ),
        }


def _save_data(data):
    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with ANALYTICS_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
        )


def record_command(command):
    command = redact_sensitive_text(command).strip()

    if not command:
        return False

    data = _load_data()

    data["total_commands"] += 1
    data["session_commands"] += 1

    data["commands"].append(
        {
            "command": command,
            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),
        }
    )

    data["commands"] = data["commands"][-2000:]

    try:
        _save_data(data)
        return True

    except OSError:
        return False


def get_total_commands():
    data = _load_data()

    return data["total_commands"]


def get_recent_commands(limit=10):
    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or limit <= 0
    ):
        return "Invalid limit. Please use a positive integer."

    data = _load_data()

    commands = data["commands"]

    if not commands:
        return "No command history available."

    recent = commands[-limit:]

    lines = []

    for number, item in enumerate(
        reversed(recent),
        start=1,
    ):
        lines.append(
            f"{number}. "
            f"{item['command']} "
            f"[{item['timestamp']}]"
        )

    return "\n".join(lines)


def get_most_used_commands(limit=10):
    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or limit <= 0
    ):
        return "Invalid limit. Please use a positive integer."

    data = _load_data()

    commands = [
        item["command"].lower()
        for item in data["commands"]
        if item.get("command")
    ]

    if not commands:
        return "No command statistics available."

    counter = Counter(commands)

    lines = []

    for number, (
        command,
        count,
    ) in enumerate(
        counter.most_common(limit),
        start=1,
    ):
        lines.append(
            f"{number}. {command} "
            f"— {count} times"
        )

    return "\n".join(lines)


def get_hourly_usage_trends():
    data = _load_data()
    hourly_counts = Counter()

    for item in data["commands"]:
        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        hourly_counts[timestamp.hour] += 1

    if not hourly_counts:
        return "No hourly usage data available."

    lines = []

    for hour in sorted(hourly_counts):
        count = hourly_counts[hour]
        command_label = "command" if count == 1 else "commands"

        lines.append(
            f"{hour:02d}:00 - {hour:02d}:59: "
            f"{count} {command_label}"
        )

    return "\n".join(lines)


def get_hourly_usage_insights():
    data = _load_data()
    hourly_counts = Counter()

    for item in data["commands"]:
        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        hourly_counts[timestamp.hour] += 1

    if not hourly_counts:
        return "No hourly usage insights available."

    highest_count = max(hourly_counts.values())
    lowest_count = min(hourly_counts.values())

    most_active_hours = [
        hour
        for hour, count in sorted(hourly_counts.items())
        if count == highest_count
    ]
    least_active_hours = [
        hour
        for hour, count in sorted(hourly_counts.items())
        if count == lowest_count
    ]

    def format_hours(hours):
        return ", ".join(
            f"{hour:02d}:00 - {hour:02d}:59"
            for hour in hours
        )

    highest_label = (
        "command" if highest_count == 1 else "commands"
    )
    lowest_label = (
        "command" if lowest_count == 1 else "commands"
    )

    return (
        f"Most Active Hour: {format_hours(most_active_hours)} "
        f"({highest_count} {highest_label})\n"
        f"Least Active Hour: {format_hours(least_active_hours)} "
        f"({lowest_count} {lowest_label})\n"
        f"Peak Usage: {highest_count} {highest_label} "
        f"at {format_hours(most_active_hours)}."
    )


def get_time_of_day_usage_analysis():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No time-of-day usage data available."

    period_counts = Counter(
        {
            "Morning": 0,
            "Afternoon": 0,
            "Evening": 0,
            "Night": 0,
        }
    )

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        hour = timestamp.hour

        if 5 <= hour < 12:
            period = "Morning"
        elif 12 <= hour < 17:
            period = "Afternoon"
        elif 17 <= hour < 21:
            period = "Evening"
        else:
            period = "Night"

        period_counts[period] += 1

    total_commands = sum(period_counts.values())

    if total_commands == 0:
        return "No time-of-day usage data available."

    lines = []

    for period, count in period_counts.items():
        percentage = (count / total_commands) * 100
        label = "command" if count == 1 else "commands"

        lines.append(
            f"{period}: {count} {label} "
            f"({percentage:.2f}%)"
        )

    highest_count = max(period_counts.values())

    busiest_periods = [
        period
        for period, count in period_counts.items()
        if count == highest_count
    ]

    busiest_label = ", ".join(busiest_periods)
    busiest_command_label = (
        "command" if highest_count == 1 else "commands"
    )

    return (
        f"Total Valid Commands: {total_commands}\n"
        + "\n".join(lines)
        + f"\nBusiest Period: {busiest_label} "
        f"({highest_count} {busiest_command_label})"
    )


def get_weekday_usage_distribution():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No weekday usage distribution data available."

    daily_counts = Counter()

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No weekday usage distribution data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    weekday_counts = Counter()
    weekday_occurrences = Counter()

    current_day = first_day

    while current_day <= last_day:
        weekday = current_day.strftime("%A")

        weekday_counts[weekday] += daily_counts.get(
            current_day,
            0,
        )
        weekday_occurrences[weekday] += 1

        current_day += timedelta(days=1)

    total_commands = sum(weekday_counts.values())

    if total_commands == 0:
        return "No weekday usage distribution data available."

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    averages = {
        weekday: (
            weekday_counts[weekday]
            / weekday_occurrences[weekday]
        )
        for weekday in weekday_order
        if weekday_occurrences[weekday] > 0
    }

    lines = []

    for weekday in weekday_order:
        count = weekday_counts[weekday]
        occurrences = weekday_occurrences[weekday]

        if occurrences == 0:
            continue

        percentage = (
            count / total_commands
        ) * 100

        average = averages[weekday]

        lines.append(
            f"{weekday}: {count} {'command' if count == 1 else 'commands'} "
            f"({percentage:.2f}%), "
            f"{occurrences} occurrences, "
            f"{average:.2f} average commands"
        )

    highest_average = max(averages.values())
    lowest_average = min(averages.values())

    busiest_days = [
        weekday
        for weekday in weekday_order
        if weekday in averages
        and averages[weekday] == highest_average
    ]

    quietest_days = [
        weekday
        for weekday in weekday_order
        if weekday in averages
        and averages[weekday] == lowest_average
    ]

    return (
        f"Total Valid Commands: {total_commands}\n"
        f"Historical Calendar Days: "
        f"{(last_day - first_day).days + 1}\n"
        + "\n".join(lines)
        + f"\nBusiest Weekday(s): "
        f"{', '.join(busiest_days)} "
        f"({highest_average:.2f} average commands)"
        + f"\nQuietest Weekday(s): "
        f"{', '.join(quietest_days)} "
        f"({lowest_average:.2f} average commands)"
    )


def get_weekday_hour_usage_heatmap():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No weekday-hour usage heatmap data available."

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    slot_counts = {
        (weekday, hour): 0
        for weekday in range(7)
        for hour in range(24)
    }

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        slot = (
            timestamp.weekday(),
            timestamp.hour,
        )

        slot_counts[slot] += 1

    total_commands = sum(slot_counts.values())

    if total_commands == 0:
        return "No weekday-hour usage heatmap data available."

    highest_count = max(slot_counts.values())
    lowest_count = min(slot_counts.values())

    busiest_slots = [
        (weekday, hour)
        for (weekday, hour), count in slot_counts.items()
        if count == highest_count
    ]

    quietest_slots = [
        (weekday, hour)
        for (weekday, hour), count in slot_counts.items()
        if count == lowest_count
    ]

    active_slots = sum(
        count > 0
        for count in slot_counts.values()
    )

    activity_score = (
        active_slots / 168
    ) * 100

    heatmap_lines = []

    for weekday in range(7):
        hourly_values = []

        for hour in range(24):
            count = slot_counts[(weekday, hour)]
            percentage = (
                count / total_commands
            ) * 100

            hourly_values.append(
                f"{hour:02d}:00={count} "
                f"({percentage:.2f}%)"
            )

        heatmap_lines.append(
            f"{weekday_order[weekday]}: "
            + " | ".join(hourly_values)
        )

    busiest_text = ", ".join(
        f"{weekday_order[weekday]} {hour:02d}:00"
        for weekday, hour in busiest_slots
    )

    quietest_text = ", ".join(
        f"{weekday_order[weekday]} {hour:02d}:00"
        for weekday, hour in quietest_slots
    )

    return (
        f"Total Valid Commands: {total_commands}\n"
        f"Weekly Time Slots Analyzed: 168\n"
        f"Active Time Slots: {active_slots}\n"
        f"Activity Score: {activity_score:.2f}%\n"
        "Weekday-Hour Heatmap "
        "(count and percentage of total commands):\n"
        + "\n".join(heatmap_lines)
        + f"\nBusiest Slot(s): {busiest_text} "
        f"({highest_count} commands)"
        + f"\nQuietest Slot(s): {quietest_text} "
        f"({lowest_count} commands)"
    )


def get_weekday_hour_usage_heatmap_data():
    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    hours = list(range(24))

    slot_counts = {
        (weekday, hour): 0
        for weekday in range(7)
        for hour in hours
    }

    data = _load_data()
    commands = data.get("commands", [])

    if isinstance(commands, list):
        for item in commands:
            if not isinstance(item, dict):
                continue

            try:
                timestamp = datetime.fromisoformat(
                    item["timestamp"]
                )
            except (ValueError, TypeError, KeyError):
                continue

            slot_counts[
                (timestamp.weekday(), timestamp.hour)
            ] += 1

    total_commands = sum(slot_counts.values())
    active_slots = sum(
        count > 0
        for count in slot_counts.values()
    )

    highest_count = max(slot_counts.values())
    lowest_count = min(slot_counts.values())

    slots = []
    for weekday, weekday_name in enumerate(weekday_order):
        hourly_data = []

        for hour in hours:
            count = slot_counts[(weekday, hour)]
            percentage = (
                count / total_commands * 100
                if total_commands
                else 0.0
            )

            hourly_data.append({
                "hour": hour,
                "count": count,
                "percentage": round(percentage, 2),
            })

        slots.append({
            "weekday": weekday_name,
            "hours": hourly_data,
        })

    busiest_slots = []
    quietest_slots = []

    if total_commands:
        for (weekday, hour), count in slot_counts.items():
            slot = {
                "weekday": weekday_order[weekday],
                "hour": hour,
                "count": count,
            }

            if count == highest_count:
                busiest_slots.append(slot)

            if count == lowest_count:
                quietest_slots.append(slot)

    return {
        "weekdays": weekday_order,
        "hours": hours,
        "total_commands": total_commands,
        "active_slots": active_slots,
        "activity_score": round(
            active_slots / 168 * 100,
            2,
        ),
        "slots": slots,
        "busiest_slots": busiest_slots,
        "quietest_slots": quietest_slots,
    }


def get_weekday_weekend_usage_comparison():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No weekday-weekend usage comparison data available."

    daily_counts = Counter()

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(item["timestamp"])
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No weekday-weekend usage comparison data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    weekday_commands = 0
    weekend_commands = 0
    weekday_days = 0
    weekend_days = 0

    current_day = first_day

    while current_day <= last_day:
        count = daily_counts.get(current_day, 0)

        if current_day.weekday() < 5:
            weekday_days += 1
            weekday_commands += count
        else:
            weekend_days += 1
            weekend_commands += count

        current_day += timedelta(days=1)

    total_commands = weekday_commands + weekend_commands
    historical_days = (last_day - first_day).days + 1

    weekday_share = weekday_commands / total_commands * 100
    weekend_share = weekend_commands / total_commands * 100

    weekday_average = (
        weekday_commands / weekday_days if weekday_days else 0
    )
    weekend_average = (
        weekend_commands / weekend_days if weekend_days else 0
    )

    if weekday_average > weekend_average:
        more_active = "Weekday"
    elif weekend_average > weekday_average:
        more_active = "Weekend"
    else:
        more_active = "Tie"

    recorded_day_names = ", ".join(
        sorted({day.strftime("%A") for day in daily_counts})
    )

    return (
        f"Total Valid Commands: {total_commands}\n"
        f"Historical Calendar Days: {historical_days}\n"
        f"Weekday Calendar Days: {weekday_days}\n"
        f"Weekend Calendar Days: {weekend_days}\n"
        f"Recorded Command Weekdays: {recorded_day_names}\n"
        f"Weekday Commands: {weekday_commands}\n"
        f"Weekend Commands: {weekend_commands}\n"
        f"Weekday Activity Share: {weekday_share:.2f}%\n"
        f"Weekend Activity Share: {weekend_share:.2f}%\n"
        f"Weekday Average: {weekday_average:.2f} commands/day\n"
        f"Weekend Average: {weekend_average:.2f} commands/day\n"
        f"More Active Group: {more_active}"
    )


def get_command_activity_streak_analysis():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No command activity streak data available."

    daily_counts = Counter()

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(item["timestamp"])
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No command activity streak data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    total_commands = sum(daily_counts.values())
    active_days = len(daily_counts)
    historical_days = (last_day - first_day).days + 1
    inactive_days = historical_days - active_days
    average_commands = total_commands / active_days

    active_streaks = []
    inactive_streaks = []

    current_day = first_day
    streak_start = first_day
    previous_active = first_day in daily_counts
    streak_length = 0

    while current_day <= last_day:
        is_active = current_day in daily_counts

        if is_active == previous_active:
            streak_length += 1
        else:
            streak_end = current_day - timedelta(days=1)

            if previous_active:
                active_streaks.append(
                    (streak_start, streak_end, streak_length)
                )
            else:
                inactive_streaks.append(
                    (streak_start, streak_end, streak_length)
                )

            streak_start = current_day
            streak_length = 1
            previous_active = is_active

        current_day += timedelta(days=1)

    streak_end = last_day

    if previous_active:
        active_streaks.append(
            (streak_start, streak_end, streak_length)
        )
    else:
        inactive_streaks.append(
            (streak_start, streak_end, streak_length)
        )

    longest_active = max(
        streak[2] for streak in active_streaks
    )

    longest_inactive = max(
        (streak[2] for streak in inactive_streaks),
        default=0,
    )

    current_streak = (
        active_streaks[-1][2]
        if active_streaks[-1][1] == last_day
        else 0
    )

    longest_active_ranges = [
        f"{start.isoformat()} to {end.isoformat()}"
        for start, end, length in active_streaks
        if length == longest_active
    ]

    longest_inactive_ranges = [
        f"{start.isoformat()} to {end.isoformat()}"
        for start, end, length in inactive_streaks
        if length == longest_inactive
    ]

    return (
        f"Total Valid Commands: {total_commands}\n"
        f"Historical Calendar Days: {historical_days}\n"
        f"Total Active Days: {active_days}\n"
        f"Total Inactive Days: {inactive_days}\n"
        f"Longest Active-Day Streak: {longest_active} days\n"
        f"Current Active-Day Streak: {current_streak} days\n"
        f"Longest Inactive-Day Gap: {longest_inactive} days\n"
        f"Average Commands per Active Day: {average_commands:.2f}\n"
        "Longest Active Streak Date Range(s): "
        f"{'; '.join(longest_active_ranges)}\n"
        "Longest Inactive Gap Date Range(s): "
        f"{'; '.join(longest_inactive_ranges) if longest_inactive_ranges else 'None'}"
    )



def get_command_activity_calendar():
    data = _load_data()
    monthly_counts = {}
    daily_counts = Counter()

    commands = data.get("commands", [])

    if not isinstance(commands, list):
        return "No command activity calendar data available."

    for item in commands:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (KeyError, TypeError, ValueError):
            continue

        activity_date = timestamp.date()
        daily_counts[activity_date] += 1

        month_key = (
            activity_date.year,
            activity_date.month,
        )
        monthly_counts[month_key] = (
            monthly_counts.get(month_key, 0) + 1
        )

    if not daily_counts:
        return "No command activity calendar data available."

    busiest_count = max(daily_counts.values())
    busiest_dates = {
        activity_date
        for activity_date, count in daily_counts.items()
        if count == busiest_count
    }

    first_date = min(daily_counts)
    last_date = max(daily_counts)

    calendar_builder = calendar.Calendar(
        firstweekday=calendar.MONDAY
    )

    lines = []
    current_year = first_date.year
    current_month = first_date.month

    while (current_year, current_month) <= (
        last_date.year,
        last_date.month,
    ):
        month_key = (current_year, current_month)
        month_total = monthly_counts.get(month_key, 0)

        lines.append(
            f"{calendar.month_name[current_month]} {current_year}"
        )
        lines.append(" Mon   Tue   Wed   Thu   Fri   Sat   Sun")

        for week in calendar_builder.monthdayscalendar(
            current_year,
            current_month,
        ):
            cells = []

            for day in week:
                if day == 0:
                    cell = "--"
                else:
                    activity_date = datetime(
                        current_year,
                        current_month,
                        day,
                    ).date()

                    count = daily_counts.get(
                        activity_date,
                        0,
                    )

                    if count:
                        marker = (
                            "*"
                            if activity_date in busiest_dates
                            else ""
                        )
                        cell = f"{day:02d}:{count}{marker}"
                    else:
                        cell = f"{day:02d}:."

                cells.append(f"{cell:>6}")

            lines.append(" ".join(cells))

        active_days = sum(
            1
            for activity_date, count in daily_counts.items()
            if (
                activity_date.year,
                activity_date.month,
            ) == month_key
            and count > 0
        )

        lines.append(
            f"Month Total: {month_total} commands"
        )
        lines.append(f"Active Days: {active_days}")
        lines.append("")

        if current_month == 12:
            current_year += 1
            current_month = 1
        else:
            current_month += 1

    busiest_date_text = ", ".join(
        activity_date.isoformat()
        for activity_date in sorted(busiest_dates)
    )

    return (
        "COMMAND ACTIVITY CALENDAR\n"
        + "\n".join(lines)
        + f"Total Commands: {sum(daily_counts.values())}\n"
        + f"Active Days: {len(daily_counts)}\n"
        + f"Busiest Day Count: {busiest_count}\n"
        + f"Busiest Date(s): {busiest_date_text}"
    )


def get_weekly_monthly_activity_comparison():
    data = _load_data()
    weekly_counts = Counter()
    monthly_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        activity_date = timestamp.date()
        week_start = activity_date - timedelta(
            days=activity_date.weekday()
        )

        weekly_counts[week_start] += 1
        monthly_counts[
            (activity_date.year, activity_date.month)
        ] += 1

    if not weekly_counts:
        return "No command activity comparison data available."

    first_week = min(weekly_counts)
    latest_week = max(weekly_counts)

    week_totals = []
    current_week = first_week

    while current_week <= latest_week:
        week_totals.append(
            weekly_counts.get(current_week, 0)
        )
        current_week += timedelta(days=7)

    first_month = min(monthly_counts)
    latest_month = max(monthly_counts)

    month_totals = []
    current_year, current_month = first_month

    while (current_year, current_month) <= latest_month:
        month_totals.append(
            monthly_counts.get(
                (current_year, current_month),
                0,
            )
        )

        if current_month == 12:
            current_year += 1
            current_month = 1
        else:
            current_month += 1

    def compare_periods(previous, latest):
        if previous == 0:
            if latest > 0:
                return "N/A (zero baseline)", "Increasing"

            return "0.00%", "Stable"

        percentage_change = (
            (latest - previous) / previous
        ) * 100

        if percentage_change > 10:
            classification = "Increasing"
        elif percentage_change < -10:
            classification = "Decreasing"
        else:
            classification = "Stable"

        return f"{percentage_change:.2f}%", classification

    lines = []

    if len(week_totals) < 2:
        lines.append(
            "Weekly comparison: Insufficient history. "
            "Weekly comparison requires at least 2 calendar weeks."
        )
    else:
        weekly_change, weekly_trend = compare_periods(
            week_totals[-2],
            week_totals[-1],
        )

        lines.extend([
            "Weekly Activity Comparison:",
            f"Previous Week Commands: {week_totals[-2]}",
            f"Latest Week Commands: {week_totals[-1]}",
            f"Weekly Percentage Change: {weekly_change}",
            f"Weekly Trend: {weekly_trend}",
        ])

    if len(month_totals) < 2:
        lines.append(
            "Monthly comparison: Insufficient history. "
            "Monthly comparison requires at least 2 calendar months."
        )
    else:
        monthly_change, monthly_trend = compare_periods(
            month_totals[-2],
            month_totals[-1],
        )

        lines.extend([
            "Monthly Activity Comparison:",
            f"Previous Month Commands: {month_totals[-2]}",
            f"Latest Month Commands: {month_totals[-1]}",
            f"Monthly Percentage Change: {monthly_change}",
            f"Monthly Trend: {monthly_trend}",
        ])

    return "\n".join(lines)


def get_command_usage_consistency():
    data = _load_data()
    daily_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No command usage consistency data available."

    total_commands = sum(daily_counts.values())
    active_days = len(daily_counts)

    average_daily_commands = (
        total_commands / active_days
    )

    highest_count = max(daily_counts.values())

    most_active_days = sorted(
        day.isoformat()
        for day, count in daily_counts.items()
        if count == highest_count
    )

    most_active_text = ", ".join(most_active_days)

    return (
        f"Total Recorded Commands: {total_commands}\n"
        f"Active Days: {active_days}\n"
        f"Average Commands per Active Day: "
        f"{average_daily_commands:.1f}\n"
        f"Most Active Day(s): {most_active_text}\n"
        f"Most Active Day Usage: {highest_count} commands"
    )


def get_command_usage_stability():
    data = _load_data()
    daily_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No command usage stability data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    daily_values = []
    current_day = first_day

    while current_day <= last_day:
        daily_values.append(
            daily_counts.get(current_day, 0)
        )
        current_day += timedelta(days=1)

    average_daily_commands = (
        sum(daily_values) / len(daily_values)
    )

    standard_deviation = pstdev(daily_values)

    variation_percentage = (
        standard_deviation / average_daily_commands
    ) * 100

    stability_score = max(
        0,
        100 - variation_percentage,
    )

    if variation_percentage <= 25:
        classification = "Stable"
    elif variation_percentage <= 50:
        classification = "Moderate"
    else:
        classification = "Unstable"

    highest_count = max(daily_values)
    lowest_count = min(daily_values)

    highest_days = []
    lowest_days = []
    current_day = first_day

    for count in daily_values:
        if count == highest_count:
            highest_days.append(current_day.isoformat())

        if count == lowest_count:
            lowest_days.append(current_day.isoformat())

        current_day += timedelta(days=1)

    return (
        f"Total Calendar Days: {len(daily_values)}\n"
        f"Average Daily Commands: "
        f"{average_daily_commands:.2f}\n"
        f"Daily Standard Deviation: "
        f"{standard_deviation:.2f}\n"
        f"Usage Variation: {variation_percentage:.2f}%\n"
        f"Stability Score: {stability_score:.2f}%\n"
        f"Stability Classification: {classification}\n"
        f"Highest Activity Day(s): "
        f"{', '.join(highest_days)} "
        f"({highest_count} commands)\n"
        f"Lowest Activity Day(s): "
        f"{', '.join(lowest_days)} "
        f"({lowest_count} commands)"
    )



def get_command_usage_prediction():
    data = _load_data()
    daily_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return (
            "Insufficient command history for prediction. "
            "At least 7 calendar days are required."
        )

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    total_calendar_days = (
        last_day - first_day
    ).days + 1

    if total_calendar_days < 7:
        return (
            "Insufficient command history for prediction. "
            f"Available: {total_calendar_days} calendar days; "
            "required: 7."
        )

    daily_values = []
    current_day = first_day

    while current_day <= last_day:
        daily_values.append(
            (
                current_day,
                daily_counts.get(current_day, 0),
            )
        )
        current_day += timedelta(days=1)

    trend_report = (
        "Usage Trend: Insufficient history "
        "(14 calendar days required)"
    )

    if total_calendar_days >= 14:
        first_period_values = [
            count for _, count in daily_values[:7]
        ]
        recent_period_values = [
            count for _, count in daily_values[-7:]
        ]

        first_period_average = (
            sum(first_period_values)
            / len(first_period_values)
        )
        recent_period_average = (
            sum(recent_period_values)
            / len(recent_period_values)
        )

        if first_period_average == 0:
            if recent_period_average > 0:
                usage_trend = "Increasing"
                trend_change = "N/A (zero baseline)"
            else:
                usage_trend = "Stable"
                trend_change = "0.00%"
        else:
            percentage_change = (
                (
                    recent_period_average
                    - first_period_average
                )
                / first_period_average
            ) * 100

            if percentage_change > 10:
                usage_trend = "Increasing"
            elif percentage_change < -10:
                usage_trend = "Decreasing"
            else:
                usage_trend = "Stable"

            trend_change = f"{percentage_change:+.2f}%"

        trend_report = (
            f"Usage Trend: {usage_trend}\n"
            f"Usage Trend Change: {trend_change}"
        )

        weekday_values = {
            weekday: []
            for weekday in range(7)
        }

        for day, count in daily_values:
            weekday_values[day.weekday()].append(count)

        prediction_method = "Historical weekday averages"

    else:
        recent_values = [
            count
            for _, count in daily_values[-7:]
        ]

        recent_average = (
            sum(recent_values) / len(recent_values)
        )

        prediction_method = "Latest 7-day average"

    forecast = []

    for offset in range(1, 8):
        forecast_day = last_day + timedelta(days=offset)

        if total_calendar_days >= 14:
            values = weekday_values[
                forecast_day.weekday()
            ]
            predicted_commands = sum(values) / len(values)
        else:
            predicted_commands = recent_average

        forecast.append(
            (forecast_day, predicted_commands)
        )

    total_prediction = sum(
        count for _, count in forecast
    )

    average_prediction = (
        total_prediction / len(forecast)
    )

    highest_prediction = max(
        count for _, count in forecast
    )
    lowest_prediction = min(
        count for _, count in forecast
    )

    busiest_days = [
        day.isoformat()
        for day, count in forecast
        if count == highest_prediction
    ]

    quietest_days = [
        day.isoformat()
        for day, count in forecast
        if count == lowest_prediction
    ]

    forecast_lines = [
        f"{day.isoformat()}: {count:.2f} commands"
        for day, count in forecast
    ]

    return (
        f"Prediction Method: {prediction_method}\n"
        f"Historical Calendar Days: {total_calendar_days}\n"
        f"{trend_report}\n"
        "Next 7 Days Forecast:\n"
        + "\n".join(forecast_lines)
        + f"\nTotal Predicted Commands: "
        f"{total_prediction:.2f}\n"
        f"Average Predicted Daily Usage: "
        f"{average_prediction:.2f}\n"
        f"Expected Busiest Day(s): "
        f"{', '.join(busiest_days)} "
        f"({highest_prediction:.2f} commands)\n"
        f"Expected Quietest Day(s): "
        f"{', '.join(quietest_days)} "
        f"({lowest_prediction:.2f} commands)"
    )


def get_command_usage_insights():
    data = _load_data()

    commands = [
        item["command"].strip().lower()
        for item in data["commands"]
        if isinstance(item.get("command"), str)
        and item["command"].strip()
    ]

    if not commands:
        return "No command usage insights available."

    counter = Counter(commands)
    total = len(commands)
    unique = len(counter)

    highest_count = max(counter.values())
    lowest_count = min(counter.values())

    most_used = sorted(
        command
        for command, count in counter.items()
        if count == highest_count
    )

    least_used = sorted(
        command
        for command, count in counter.items()
        if count == lowest_count
    )

    most_used_text = ", ".join(
        f"{command} ({count} uses, {count / total * 100:.1f}%)"
        for command in most_used
        for count in [counter[command]]
    )

    least_used_text = ", ".join(
        f"{command} ({count} uses, {count / total * 100:.1f}%)"
        for command in least_used
        for count in [counter[command]]
    )

    return (
        f"Total Recorded Commands: {total}\n"
        f"Unique Commands: {unique}\n"
        f"Most Used Command(s): {most_used_text}\n"
        f"Least Used Command(s): {least_used_text}"
    )


def get_command_usage_distribution():
    data = _load_data()

    commands = [
        item["command"].strip().lower()
        for item in data["commands"]
        if isinstance(item, dict)
        and isinstance(item.get("command"), str)
        and item["command"].strip()
    ]

    if not commands:
        return "No command usage distribution available."

    usage_counts = Counter(commands)
    unique_commands = len(usage_counts)

    used_once = sum(count == 1 for count in usage_counts.values())
    used_twice = sum(count == 2 for count in usage_counts.values())
    used_three_or_more = sum(
        count >= 3 for count in usage_counts.values()
    )

    return (
        f"Unique Commands Analyzed: {unique_commands}\n"
        f"Commands Used Once: {used_once} "
        f"({used_once / unique_commands * 100:.1f}%)\n"
        f"Commands Used Twice: {used_twice} "
        f"({used_twice / unique_commands * 100:.1f}%)\n"
        f"Commands Used 3+ Times: {used_three_or_more} "
        f"({used_three_or_more / unique_commands * 100:.1f}%)"
    )


def get_command_usage_diversity():
    data = _load_data()

    commands = [
        item["command"].strip().lower()
        for item in data["commands"]
        if isinstance(item, dict)
        and isinstance(item.get("command"), str)
        and item["command"].strip()
    ]

    if not commands:
        return "No command usage diversity available."

    usage_counts = Counter(commands)
    total_commands = len(commands)
    unique_commands = len(usage_counts)

    diversity_percentage = (
        unique_commands / total_commands * 100
    )

    highest_count = max(usage_counts.values())
    most_used_commands = sorted(
        command
        for command, count in usage_counts.items()
        if count == highest_count
    )

    most_used_share = (
        highest_count / total_commands * 100
    )

    most_used_text = ", ".join(most_used_commands)

    usage_pattern = (
        "Concentrated"
        if most_used_share >= 50
        else "Diverse"
    )

    return (
        f"Total Recorded Commands: {total_commands}\n"
        f"Unique Commands: {unique_commands}\n"
        f"Command Diversity: {diversity_percentage:.1f}%\n"
        f"Most Used Command(s): {most_used_text}\n"
        f"Most Used Command Share: {most_used_share:.1f}%\n"
        f"Usage Pattern: {usage_pattern}"
    )




def get_command_usage_anomalies():
    data = _load_data()
    daily_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No command usage anomaly data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    daily_values = []
    daily_records = []
    current_day = first_day

    while current_day <= last_day:
        count = daily_counts.get(current_day, 0)
        daily_values.append(count)
        daily_records.append((current_day, count))
        current_day += timedelta(days=1)

    total_days = len(daily_values)

    if total_days < 7:
        return (
            "Insufficient history for anomaly detection.\n"
            f"Available Calendar Days: {total_days}\n"
            "Required Calendar Days: 7"
        )

    average_daily_commands = (
        sum(daily_values) / total_days
    )
    standard_deviation = pstdev(daily_values)

    if standard_deviation == 0:
        return (
            f"Historical Calendar Days: {total_days}\n"
            f"Average Daily Commands: "
            f"{average_daily_commands:.2f}\n"
            "Anomalies Detected: 0\n"
            "Anomaly Status: No unusual variation detected."
        )

    upper_limit = (
        average_daily_commands
        + 2 * standard_deviation
    )
    lower_limit = max(
        0,
        average_daily_commands
        - 2 * standard_deviation,
    )

    anomalies = []

    for current_day, count in daily_records:
        if count > upper_limit:
            anomalies.append(
                f"{current_day.isoformat()}: Spike "
                f"({count} commands)"
            )
        elif count < lower_limit:
            anomalies.append(
                f"{current_day.isoformat()}: Drop "
                f"({count} commands)"
            )

    anomaly_status = (
        "Unusual usage patterns detected."
        if anomalies
        else "No unusual usage patterns detected."
    )

    anomaly_details = (
        "\n".join(anomalies)
        if anomalies
        else "None"
    )

    return (
        f"Historical Calendar Days: {total_days}\n"
        f"Average Daily Commands: "
        f"{average_daily_commands:.2f}\n"
        f"Daily Standard Deviation: "
        f"{standard_deviation:.2f}\n"
        f"Upper Anomaly Limit: {upper_limit:.2f}\n"
        f"Lower Anomaly Limit: {lower_limit:.2f}\n"
        f"Anomalies Detected: {len(anomalies)}\n"
        f"Anomaly Status: {anomaly_status}\n"
        f"Anomaly Details:\n{anomaly_details}"
    )


def get_command_frequency_anomalies():
    data = _load_data()
    commands = data.get("commands", [])

    if not isinstance(commands, list) or not commands:
        return "No command frequency change data available."

    command_records = []

    for item in commands:
        if not isinstance(item, dict):
            continue

        command = item.get("command")

        if not isinstance(command, str) or not command.strip():
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        command_records.append(
            (timestamp.date(), command.strip().casefold())
        )

    if not command_records:
        return "No command frequency change data available."

    first_day = min(record[0] for record in command_records)
    last_day = max(record[0] for record in command_records)

    total_days = (last_day - first_day).days + 1

    if total_days < 14:
        return (
            "Insufficient history for command frequency analysis.\n"
            f"Available Calendar Days: {total_days}\n"
            "14 calendar days required."
        )

    previous_counts = Counter()
    recent_counts = Counter()

    previous_end = first_day + timedelta(days=7)
    recent_start = last_day - timedelta(days=6)

    for current_day, command in command_records:
        if first_day <= current_day < previous_end:
            previous_counts[command] += 1
        elif recent_start <= current_day <= last_day:
            recent_counts[command] += 1

    changes = []

    for command in sorted(
        set(previous_counts) | set(recent_counts)
    ):
        previous = previous_counts.get(command, 0)
        recent = recent_counts.get(command, 0)

        if previous == 0 and recent > 0:
            classification = "New"
            percentage_text = "N/A"
        elif previous > 0 and recent == 0:
            classification = "Decreasing"
            percentage_text = "-100.00%"
        else:
            percentage_change = (
                (recent - previous) / previous
            ) * 100

            if percentage_change > 10:
                classification = "Increasing"
            elif percentage_change < -10:
                classification = "Decreasing"
            else:
                continue

            percentage_text = f"{percentage_change:+.2f}%"

        changes.append(
            f"{command}: {classification} "
            f"({percentage_text}; {previous} -> {recent})"
        )

    change_details = (
        "\n".join(changes)
        if changes
        else "No unusual command frequency changes detected."
    )

    return (
        f"Historical Calendar Days: {total_days}\n"
        f"Previous Period Commands: "
        f"{sum(previous_counts.values())}\n"
        f"Recent Period Commands: "
        f"{sum(recent_counts.values())}\n"
        f"Frequency Changes Detected: {len(changes)}\n"
        f"Command Frequency Changes:\n{change_details}"
    )


def get_command_usage_trend():
    data = _load_data()
    daily_counts = Counter()

    for item in data["commands"]:
        if not isinstance(item, dict):
            continue

        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )
        except (ValueError, TypeError, KeyError):
            continue

        daily_counts[timestamp.date()] += 1

    if not daily_counts:
        return "No command usage trend data available."

    first_day = min(daily_counts)
    last_day = max(daily_counts)

    daily_values = []
    current_day = first_day

    while current_day <= last_day:
        daily_values.append(daily_counts.get(current_day, 0))
        current_day += timedelta(days=1)

    total_days = len(daily_values)

    if total_days < 14:
        return (
            "Insufficient history for trend analysis.\n"
            f"Available Calendar Days: {total_days}\n"
            "Required Calendar Days: 14"
        )

    split_index = total_days // 2
    first_period = daily_values[:split_index]
    second_period = daily_values[split_index:]

    first_average = sum(first_period) / len(first_period)
    second_average = sum(second_period) / len(second_period)

    if first_average == 0:
        if second_average > 0:
            percentage_change = None
            classification = "Increasing"
        else:
            percentage_change = 0.0
            classification = "Stable"
    else:
        percentage_change = (
            (second_average - first_average) / first_average
        ) * 100

        if percentage_change > 10:
            classification = "Increasing"
        elif percentage_change < -10:
            classification = "Decreasing"
        else:
            classification = "Stable"

    percentage_text = (
        "N/A (zero baseline)"
        if percentage_change is None
        else f"{percentage_change:.2f}%"
    )

    return (
        f"Historical Calendar Days: {total_days}\n"
        f"First Period Days: {len(first_period)}\n"
        f"Second Period Days: {len(second_period)}\n"
        f"First Period Average: {first_average:.2f} commands\n"
        f"Second Period Average: {second_average:.2f} commands\n"
        f"Usage Percentage Change: {percentage_text}\n"
        f"Usage Trend: {classification}"
    )


def get_session_statistics():
    data = _load_data()

    return (
        f"Session Started: "
        f"{data['session_started']}\n"
        f"Session Commands: "
        f"{data['session_commands']}\n"
        f"Total Commands: "
        f"{data['total_commands']}"
    )


def reset_session():
    data = _load_data()

    data["session_commands"] = 0
    data["session_started"] = (
        datetime.now().isoformat(
            timespec="seconds"
        )
    )

    try:
        _save_data(data)
        return "Session statistics reset."

    except OSError as error:
        return (
            f"Could not reset session statistics: "
            f"{error}"
        )


def get_analytics_report():
    return (
        "JERVIS COMMAND ANALYTICS\n\n"
        f"Total Commands: "
        f"{get_total_commands()}\n\n"
        "Most Used Commands:\n"
        f"{get_most_used_commands(5)}\n\n"
        "Recent Commands:\n"
        f"{get_recent_commands(5)}\n\n"
        "Hourly Usage Trends:\n"
        f"{get_hourly_usage_trends()}\n\n"
        "Command Usage Insights:\n"
        f"{get_command_usage_insights()}\n\n"
        "Command Usage Distribution:\n"
        f"{get_command_usage_distribution()}\n\n"
        "Command Usage Diversity:\n"
        f"{get_command_usage_diversity()}\n\n"
        "Hourly Usage Insights:\n"
        f"{get_hourly_usage_insights()}\n\n"
        "Time-of-Day Usage Analysis:\n"
        f"{get_time_of_day_usage_analysis()}\n\n"
        "Weekday Usage Distribution:\n"
        f"{get_weekday_usage_distribution()}\n\n"
        "Weekday-Hour Usage Heatmap:\n"
        f"{get_weekday_hour_usage_heatmap()}\n\n"
        "Weekday vs Weekend Usage Comparison:\n"
        f"{get_weekday_weekend_usage_comparison()}\n\n"
        "Command Activity Streak Analysis:\n"
        f"{get_command_activity_streak_analysis()}\n\n"
        "Command Activity Calendar:\n"
        f"{get_command_activity_calendar()}\n\n"
        "Weekly and Monthly Activity Comparison:\n"
        f"{get_weekly_monthly_activity_comparison()}\n\n"
        "Command Usage Consistency:\n"
        f"{get_command_usage_consistency()}\n\n"
        "Command Usage Stability:\n"
        f"{get_command_usage_stability()}\n\n"
        "Command Usage Prediction:\n"
        f"{get_command_usage_prediction()}\n\n"
        "Command Usage Anomalies:\n"
        f"{get_command_usage_anomalies()}\n\n"
        "Command Frequency Changes:\n"
        f"{get_command_frequency_anomalies()}\n\n"
        "Command Usage Trend:\n"
        f"{get_command_usage_trend()}\n\n"
        "Session Statistics:\n"
        f"{get_session_statistics()}"
    )


if __name__ == "__main__":
    record_command("health check")
    record_command("system monitor")
    record_command("health check")

    print(
        get_analytics_report()
    )
