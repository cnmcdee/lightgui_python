"""XFrame widgets: the home-brewed widget set the canvas draws with Cairo.

GTK is IDE chrome only; the canvas itself is XFrame-native, like the
C and Rust designers.
"""

from lightgui.xframe.core import (  # noqa: F401
    HANDLE_HIT_PAD,
    HANDLE_SIZE,
    DBLCLICK_MS,
    DRAG_THRESHOLD,
    MIN_WIDTH,
    MIN_HEIGHT,
    Widget,
    create,
    lookup,
    is_known_kind,
)
from lightgui.xframe import palette  # noqa: F401

__all__ = [
    "HANDLE_SIZE", "HANDLE_HIT_PAD", "DBLCLICK_MS", "DRAG_THRESHOLD",
    "MIN_WIDTH", "MIN_HEIGHT",
    "Widget", "create", "lookup", "is_known_kind", "palette",
]
