from core import brain, job_application_handlers


def test_brain_routes_job_application_report_to_handler(monkeypatch):
    monkeypatch.setattr(
        job_application_handlers,
        "handle_get_job_application_report",
        lambda command: "HANDLER REPORT",
    )

    result = brain.process_command("job application report")

    assert result == "HANDLER REPORT"


def test_brain_routes_application_commands_alias_to_handler(monkeypatch):
    monkeypatch.setattr(
        job_application_handlers,
        "handle_get_job_application_commands",
        lambda command: "HANDLER COMMANDS",
    )

    result = brain.process_command("application commands")

    assert result == "HANDLER COMMANDS"


def test_brain_routes_search_preserving_original_case(monkeypatch):
    called = {}

    def fake_handler(command):
        called["command"] = command
        return "HANDLER SEARCH"

    monkeypatch.setattr(
        job_application_handlers,
        "handle_search_job_applications",
        fake_handler,
    )

    result = brain.process_command("search applications Python Developer")

    assert result == "HANDLER SEARCH"
    assert called["command"] == "search applications Python Developer"


def test_brain_routes_filter_preserving_original_case(monkeypatch):
    called = {}

    def fake_handler(command):
        called["command"] = command
        return "HANDLER FILTER"

    monkeypatch.setattr(
        job_application_handlers,
        "handle_filter_job_applications",
        fake_handler,
    )

    result = brain.process_command("filter applications Status | Applied")

    assert result == "HANDLER FILTER"
    assert called["command"] == "filter applications Status | Applied"


def test_brain_routes_sort_preserving_original_case(monkeypatch):
    called = {}

    def fake_handler(command):
        called["command"] = command
        return "HANDLER SORT"

    monkeypatch.setattr(
        job_application_handlers,
        "handle_sort_job_applications",
        fake_handler,
    )

    result = brain.process_command("sort applications by Priority")

    assert result == "HANDLER SORT"
    assert called["command"] == "sort applications by Priority"
