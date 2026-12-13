"""Keyboard shortcut helpers for JERVIS-X GUI."""

import tkinter as tk

SIDEBAR_SHORTCUT_PAGES = (
    "Dashboard",
    "Chat",
    "Calculator",
    "Tasks",
    "Notes",
    "Reminders",
    "History",
    "Weather",
    "News",
)


def get_shortcut_page(keysym):
    """Return the sidebar page assigned to Ctrl+1 through Ctrl+9."""
    if not isinstance(keysym, str):
        return None

    if len(keysym) != 1 or keysym not in "123456789":
        return None

    return SIDEBAR_SHORTCUT_PAGES[int(keysym) - 1]


def get_control_shortcut_page(keysym, state):
    """Return a page only when Ctrl+1 through Ctrl+9 is pressed."""
    if not isinstance(state, int) or isinstance(state, bool):
        return None

    if state & 0x4 != 0x4:
        return None

    if state & ~0x4:
        return None

    return get_shortcut_page(keysym)


EDITABLE_WIDGET_CLASSES = frozenset(
    {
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
    }
)


def is_editable_widget(widget_class):
    """Return whether a focused widget accepts text or editable input."""
    if not isinstance(widget_class, str):
        return False

    return widget_class in EDITABLE_WIDGET_CLASSES


def prepare_button_for_keyboard_navigation(button):
    """Enable keyboard focus on a CustomTkinter button's internal canvas."""
    try:
        canvas = getattr(button, "_canvas", None)
    except (AttributeError, tk.TclError):
        return False

    if canvas is None:
        return False

    try:
        canvas.configure(takefocus=1)
        return True
    except (AttributeError, TypeError, tk.TclError):
        return False


def activate_button_from_keyboard(button, keysym):
    """Activate an enabled button using Enter or Space."""
    if not isinstance(keysym, str):
        return None

    if keysym not in {"Return", "KP_Enter", "space"}:
        return None

    try:
        state = getattr(button, "_state", None)
    except (AttributeError, tk.TclError):
        return None

    if state == "disabled":
        return "break"

    try:
        invoke = getattr(button, "invoke", None)
    except (AttributeError, tk.TclError):
        return None

    if not callable(invoke):
        return None

    invoke()
    return "break"
