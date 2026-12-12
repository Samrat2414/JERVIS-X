"""Keyboard shortcut helpers for JERVIS-X GUI."""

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

    if not state & 0x4:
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
