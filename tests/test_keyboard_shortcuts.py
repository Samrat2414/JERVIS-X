import pytest

from gui.keyboard_shortcuts import (
    SIDEBAR_SHORTCUT_PAGES,
    get_shortcut_page,
)


@pytest.mark.parametrize(
    ("keysym", "expected"),
    [
        ("1", "Dashboard"),
        ("2", "Chat"),
        ("3", "Calculator"),
        ("4", "Tasks"),
        ("5", "Notes"),
        ("6", "Reminders"),
        ("7", "History"),
        ("8", "Weather"),
        ("9", "News"),
    ],
)
def test_get_shortcut_page_maps_digits_to_sidebar_pages(keysym, expected):
    assert get_shortcut_page(keysym) == expected


@pytest.mark.parametrize(
    "keysym",
    ["0", "10", "", "a", "Control_L", None, 1, []],
)
def test_get_shortcut_page_rejects_invalid_keysym(keysym):
    assert get_shortcut_page(keysym) is None


def test_sidebar_shortcut_pages_contains_exactly_nine_pages():
    assert len(SIDEBAR_SHORTCUT_PAGES) == 9
    assert len(set(SIDEBAR_SHORTCUT_PAGES)) == 9


@pytest.mark.parametrize(
    ("keysym", "state", "expected"),
    [
        ("1", 0x4, "Dashboard"),
        ("9", 0x4, "News"),
        ("1", 0, None),
        ("2", 0x1, None),
        ("0", 0x4, None),
        ("a", 0x4, None),
    ],
)
def test_get_shortcut_page_requires_control_modifier(
    keysym,
    state,
    expected,
):
    from gui.keyboard_shortcuts import get_control_shortcut_page

    assert get_control_shortcut_page(keysym, state) == expected


@pytest.mark.parametrize(
    "widget_class",
    [
        "CTkEntry",
        "CTkTextbox",
        "CTkComboBox",
        "Entry",
        "Combobox",
        "Text",
        "TEntry",
        "TCombobox",
        "Spinbox",
        "TSpinbox",
    ],
)
def test_editable_widget_classes_block_shortcuts(widget_class):
    from gui.keyboard_shortcuts import is_editable_widget

    assert is_editable_widget(widget_class) is True


@pytest.mark.parametrize(
    "widget_class",
    ["CTkButton", "Button", "Frame", "CTkFrame", "Label"],
)
def test_non_editable_widget_classes_allow_shortcuts(widget_class):
    from gui.keyboard_shortcuts import is_editable_widget

    assert is_editable_widget(widget_class) is False
