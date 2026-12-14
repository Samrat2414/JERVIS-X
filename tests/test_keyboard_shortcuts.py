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


def test_prepare_button_for_keyboard_navigation_enables_canvas_focus():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import (
        prepare_button_for_keyboard_navigation,
    )

    canvas = Mock()
    button = Mock()
    button._canvas = canvas

    assert prepare_button_for_keyboard_navigation(button) is True
    canvas.configure.assert_called_once_with(takefocus=1)


def test_prepare_button_for_keyboard_navigation_rejects_missing_canvas():
    from gui.keyboard_shortcuts import (
        prepare_button_for_keyboard_navigation,
    )

    assert prepare_button_for_keyboard_navigation(object()) is False


def test_activate_button_from_keyboard_accepts_supported_keys():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    for keysym in ("Return", "KP_Enter", "space"):
        button = Mock()
        button._state = "normal"

        assert activate_button_from_keyboard(button, keysym) == "break"
        button.invoke.assert_called_once()


def test_activate_button_from_keyboard_ignores_other_keys():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    button = Mock()

    assert activate_button_from_keyboard(button, "Tab") is None
    button.invoke.assert_not_called()


def test_activate_button_from_keyboard_ignores_disabled_button():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    button = Mock()
    button._state = "disabled"

    assert activate_button_from_keyboard(button, "Return") == "break"
    button.invoke.assert_not_called()


def test_activate_button_from_keyboard_rejects_invalid_keys():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    button = Mock()
    button._state = "normal"

    for keysym in (None, [], 123, {}, "Tab", "Escape"):
        assert activate_button_from_keyboard(button, keysym) is None

    button.invoke.assert_not_called()



def test_prepare_button_for_keyboard_navigation_handles_configure_error():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import (
        prepare_button_for_keyboard_navigation,
    )

    button = Mock()
    button._canvas.configure.side_effect = TypeError(
        "unsupported option"
    )

    assert prepare_button_for_keyboard_navigation(button) is False



@pytest.mark.parametrize(
    "state",
    [0x5, 0xC],
)
def test_get_control_shortcut_page_rejects_extra_modifiers(state):
    from gui.keyboard_shortcuts import get_control_shortcut_page

    assert get_control_shortcut_page("1", state) is None


@pytest.mark.parametrize("state", [True, False])
def test_get_control_shortcut_page_rejects_boolean_state(state):
    from gui.keyboard_shortcuts import get_control_shortcut_page

    assert get_control_shortcut_page("1", state) is None


def test_prepare_button_for_keyboard_navigation_handles_tcl_error():
    import tkinter as tk
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import (
        prepare_button_for_keyboard_navigation,
    )

    button = Mock()
    button._canvas.configure.side_effect = tk.TclError(
        "widget has been destroyed"
    )

    assert prepare_button_for_keyboard_navigation(button) is False


def test_activate_button_from_keyboard_propagates_callback_error():
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    button = Mock()
    button._state = "normal"
    button.invoke.side_effect = RuntimeError("callback failed")

    with pytest.raises(RuntimeError, match="callback failed"):
        activate_button_from_keyboard(button, "Return")

    button.invoke.assert_called_once()


def test_sidebar_shortcut_handles_widget_class_tcl_error():
    import tkinter as tk
    from unittest.mock import Mock

    from gui.app import JervisApp

    app = Mock()
    app.pages = {"Dashboard": Mock()}
    app.focus_get.return_value = Mock(
        winfo_toplevel=Mock(return_value=app),
        winfo_class=Mock(
            side_effect=tk.TclError("widget has been destroyed")
        ),
    )
    app.grab_current.return_value = None

    event = Mock(keysym="1", state=0x4)

    assert JervisApp._handle_sidebar_shortcut(app, event) is None
    app.show_page.assert_not_called()


def test_sidebar_shortcut_handles_focus_get_tcl_error():
    import tkinter as tk
    from unittest.mock import Mock

    from gui.app import JervisApp

    app = Mock()
    app.focus_get.side_effect = tk.TclError("application has been destroyed")

    event = Mock(keysym="1", state=0x4)

    assert JervisApp._handle_sidebar_shortcut(app, event) is None
    app.show_page.assert_not_called()


@pytest.mark.parametrize(
    "event",
    [
        object(),
        type("EventWithoutState", (), {"keysym": "1"})(),
    ],
)
def test_sidebar_shortcut_handles_missing_event_attributes(event):
    from unittest.mock import Mock

    from gui.app import JervisApp

    app = Mock()

    assert JervisApp._handle_sidebar_shortcut(app, event) is None
    app.show_page.assert_not_called()


def test_activate_button_from_keyboard_handles_state_tcl_error():
    import tkinter as tk

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    class BrokenButton:
        @property
        def _state(self):
            raise tk.TclError("widget has been destroyed")

    button = BrokenButton()

    assert activate_button_from_keyboard(button, "Return") is None


def test_activate_button_from_keyboard_handles_invoke_attribute_tcl_error():
    import tkinter as tk

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    class BrokenButton:
        _state = "normal"

        @property
        def invoke(self):
            raise tk.TclError("widget has been destroyed")

    assert activate_button_from_keyboard(BrokenButton(), "Return") is None


def test_activate_button_from_keyboard_propagates_callback_tcl_error():
    import tkinter as tk
    from unittest.mock import Mock

    from gui.keyboard_shortcuts import activate_button_from_keyboard

    button = Mock()
    button._state = "normal"
    button.invoke.side_effect = tk.TclError("callback failed")

    with pytest.raises(tk.TclError, match="callback failed"):
        activate_button_from_keyboard(button, "Return")

    button.invoke.assert_called_once()


def test_prepare_button_for_keyboard_navigation_handles_canvas_attribute_tcl_error():
    import tkinter as tk

    from gui.keyboard_shortcuts import (
        prepare_button_for_keyboard_navigation,
    )

    class BrokenButton:
        @property
        def _canvas(self):
            raise tk.TclError("widget has been destroyed")

    assert prepare_button_for_keyboard_navigation(BrokenButton()) is False
