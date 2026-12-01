"""XFrame core: widget base class, registry, draw dispatch, hit-testing.

Ports the interaction constants and geometry of the C designer
(src/xframe_canvas_core.cpp) and the Rust designer
(crates/lightgui-designer/src/canvas.rs):

- handles are 13px, hit-tested with an 8px pad on every side
- double-click: two presses within 450ms on the same widget show the
  handles, regardless of a small jiggle between the presses
- drag threshold: 8px — sub-8px motion must not move the widget
- resize handles clamp to a 24x16 minimum and to x/y >= 0

Setters are state-only: they update the widget's geometry/props and
never draw. The host (the canvas) redraws. Same convention as C/Rust.

Draw dispatch is by archetype (the Rust port's model: a small set of
archetype classes parameterised by ``kind``, not 547 widget classes).
Each archetype draws itself with Cairo on the canvas context. The
Phase 1 drawings are deliberately simple but recognisable — faithful
per-widget rendering is Phase 2/6 work.
"""

import math

from lightgui.xframe import palette as _palette

# --- interaction constants (C xframe_canvas_core.cpp / Rust canvas.rs) ---
HANDLE_SIZE = 13
HANDLE_HIT_PAD = 8
DRAG_THRESHOLD = 8
DBLCLICK_MS = 450
MIN_WIDTH = 24
MIN_HEIGHT = 16
HANDLE_COUNT = 8

# Handle order: NW, N, NE, E, SE, S, SW, W (same as C/Rust).
HANDLE_NAMES = ("NW", "N", "NE", "E", "SE", "S", "SW", "W")

# Selection outline colour (Rust: 37, 99, 235) and handle fill
# (C/Rust: 255, 127, 0).
SELECT_RGB = (37 / 255, 99 / 255, 235 / 255)
HANDLE_RGB = (1.0, 127 / 255, 0.0)

GRID_STEP = 24


def _rgb(cr, rgb, alpha=1.0):
    cr.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)


def _fit_text(cr, text, max_width):
    """Truncate *text* with an ellipsis so it fits *max_width*."""
    if cr.text_extents(text)[2] <= max_width:
        return text
    while text and cr.text_extents(text + "...")[2] > max_width:
        text = text[:-1]
    return text + "..." if text else ""


def _text(cr, text, x, y, size=13, rgb=(0.12, 0.12, 0.12), align="left",
          max_width=None, bold=False):
    """Draw one line of text with the Cairo toy font API."""
    if not text:
        return
    cr.save()
    cr.select_font_face("Sans", 0, 1 if bold else 0)
    cr.set_font_size(size)
    if max_width is not None:
        text = _fit_text(cr, text, max_width)
    _rgb(cr, rgb)
    if align == "center":
        w = cr.text_extents(text)[2]
        x -= w / 2
    elif align == "right":
        w = cr.text_extents(text)[2]
        x -= w
    cr.move_to(x, y)
    cr.show_text(text)
    cr.restore()


def _box(cr, x, y, w, h, fill, stroke=(0.5, 0.5, 0.5), line_width=1.0):
    cr.save()
    cr.set_line_width(line_width)
    _rgb(cr, fill)
    cr.rectangle(x + 0.5, y + 0.5, w - 1, h - 1)
    cr.fill_preserve()
    _rgb(cr, stroke)
    cr.stroke()
    cr.restore()


class Widget:
    """One placed XFrame widget.

    ``kind`` is the registry name (e.g. ``"GtkButton"``); ``name`` is the
    instance name (e.g. ``"GtkButton_001"``). Geometry and ``props`` are
    plain state; ``set_*`` methods never draw.
    """

    ARCHETYPE = "Display"

    def __init__(self, kind, name, x=0, y=0, width=100, height=30,
                 props=None, signals=None, widget_id=-1):
        self.kind = kind
        self.name = name
        self.x = int(x)
        self.y = int(y)
        # Model state only needs a positive size; the 24x16 floor is a
        # canvas interaction minimum (see set_bounds), not a model one,
        # so a .fdj file holding a 10x10 widget loads as 10x10, like
        # the C loader (which clamps to 10).
        self.width = max(int(width), 1)
        self.height = max(int(height), 1)
        self.props = dict(props) if props else {}
        self.signals = list(signals) if signals else []
        self.id = widget_id
        # Canvas-owned UI state (not saved in .fdj).
        self.selected = False
        self.handles_on = False

    # --- archetype ------------------------------------------------------
    @property
    def archetype(self):
        entry = _palette.find(self.kind)
        if entry is not None:
            return entry.archetype
        return self.ARCHETYPE

    @property
    def default_width(self):
        entry = _palette.find(self.kind)
        return entry.default_w if entry is not None else 100

    @property
    def default_height(self):
        entry = _palette.find(self.kind)
        return entry.default_h if entry is not None else 30

    # --- state-only setters (the host redraws) -------------------------
    def set_bounds(self, x, y, width, height):
        """Canvas-side bounds set (handle drag): 24x16 minimum and
        x/y >= 0, mirroring C apply_handle_drag."""
        self.x = max(int(x), 0)
        self.y = max(int(y), 0)
        self.width = max(int(width), MIN_WIDTH)
        self.height = max(int(height), MIN_HEIGHT)

    def move_to(self, x, y):
        self.x = max(int(x), 0)
        self.y = max(int(y), 0)

    def resize_to(self, width, height):
        # Model resize: 10px floor, the same as the C .fdj loader.
        self.width = max(int(width), 10)
        self.height = max(int(height), 10)

    def set_prop(self, name, value):
        """Store a property value (as a string). No live apply here."""
        self.props[str(name)] = "" if value is None else str(value)

    def get_prop(self, name, default=""):
        return self.props.get(str(name), default)

    def set_text(self, value):
        self.set_prop("text", value)

    @property
    def text(self):
        """Display text: the text/label prop, else the instance name."""
        return (self.props.get("text") or self.props.get("label")
                or self.name)

    # --- hit-testing ----------------------------------------------------
    def contains(self, px, py):
        return (self.x <= px <= self.x + self.width
                and self.y <= py <= self.y + self.height)

    def handle_centre(self, index):
        """Centre of handle *index* (0=NW .. 7=W); corners sit on the
        widget corners, edge handles on the edge midpoints."""
        cx = self.x + self.width // 2
        cy = self.y + self.height // 2
        xs = [self.x, cx, self.x + self.width, self.x + self.width,
              self.x + self.width, cx, self.x, self.x]
        ys = [self.y, self.y, self.y, cy,
              self.y + self.height, self.y + self.height,
              self.y + self.height, cy]
        return xs[index], ys[index]

    def handle_rect(self, index):
        cx, cy = self.handle_centre(index)
        return (cx - HANDLE_SIZE // 2, cy - HANDLE_SIZE // 2,
                HANDLE_SIZE, HANDLE_SIZE)

    def handle_at(self, px, py):
        """Handle index at (px, py), or -1. Only when handles are on."""
        if not self.handles_on:
            return -1
        for i in range(HANDLE_COUNT):
            hx, hy, hw, hh = self.handle_rect(i)
            if (hx - HANDLE_HIT_PAD <= px <= hx + hw + HANDLE_HIT_PAD
                    and hy - HANDLE_HIT_PAD <= py <= hy + hh + HANDLE_HIT_PAD):
                return i
        return -1

    def apply_handle_drag(self, index, dx, dy):
        """Resize/move by dragging handle *index* by (dx, dy).
        Mirrors C apply_handle_drag / Rust apply_handle_drag."""
        x, y, w, h = self.x, self.y, self.width, self.height
        if index == 0:    # NW
            x += dx; y += dy; w -= dx; h -= dy
        elif index == 1:  # N
            y += dy; h -= dy
        elif index == 2:  # NE
            y += dy; w += dx; h -= dy
        elif index == 3:  # E
            w += dx
        elif index == 4:  # SE
            w += dx; h += dy
        elif index == 5:  # S
            h += dy
        elif index == 6:  # SW
            x += dx; w -= dx; h += dy
        else:             # W
            x += dx; w -= dx
        self.set_bounds(x, y, w, h)

    # --- drawing --------------------------------------------------------
    def draw(self, cr):
        """Draw the widget at its bounds. Dispatches on archetype."""
        cr.save()
        cr.translate(self.x, self.y)
        cr.rectangle(0, 0, self.width, self.height)
        cr.clip()
        self._draw(cr)
        cr.restore()

    def _draw(self, cr):
        _draw_display(cr, self)


# --- archetype widgets ---------------------------------------------------
# One class per Rust Archetype enum value. Phase 1 drawings are simple
# but recognisable; faithful per-widget rendering is later-phase work.

class ButtonWidget(Widget):
    ARCHETYPE = "Button"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (0.92, 0.92, 0.92),
             (0.45, 0.45, 0.45))
        cr.save()
        _rgb(cr, (1.0, 1.0, 1.0), 0.6)
        cr.rectangle(1, 1, self.width - 2, max(self.height / 2 - 1, 1))
        cr.fill()
        cr.restore()
        _text(cr, self.text, self.width / 2, self.height / 2 + 5,
              align="center", max_width=self.width - 12)


class ToggleWidget(Widget):
    ARCHETYPE = "Toggle"

    def _draw(self, cr):
        if self.kind in ("GtkSwitch", "TSwitch"):
            _draw_switch(cr, self)
            return
        box = 14
        y = (self.height - box) / 2
        _box(cr, 4, y, box, box, (1.0, 1.0, 1.0), (0.4, 0.4, 0.4))
        if "Radio" in self.kind or "TRadio" in self.kind:
            cr.save()
            _rgb(cr, (0.2, 0.2, 0.2))
            cr.arc(4 + box / 2, y + box / 2, 3.5, 0, 2 * math.pi)
            cr.fill()
            cr.restore()
        elif self.get_prop("checked", "false") in ("true", "1"):
            cr.save()
            _rgb(cr, (0.2, 0.2, 0.2))
            cr.set_line_width(2)
            cr.move_to(7, y + 7)
            cr.line_to(10, y + 11)
            cr.line_to(16, y + 4)
            cr.stroke()
            cr.restore()
        _text(cr, self.text, 24, self.height / 2 + 5,
              max_width=self.width - 28)


def _draw_switch(cr, widget):
    w, h = widget.width, widget.height
    track_h = min(20, h - 4)
    y = (h - track_h) / 2
    cr.save()
    _rgb(cr, (0.75, 0.75, 0.75))
    cr.rectangle(2, y, w - 4, track_h)
    cr.fill()
    _rgb(cr, (1.0, 1.0, 1.0))
    cr.arc(2 + track_h / 2, y + track_h / 2, track_h / 2 - 1, 0,
           2 * math.pi)
    cr.fill()
    cr.restore()


class LabelWidget(Widget):
    ARCHETYPE = "Label"

    def _draw(self, cr):
        _text(cr, self.text, 2, self.height / 2 + 5,
              max_width=self.width - 4)


class EntryWidget(Widget):
    ARCHETYPE = "Entry"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (1.0, 1.0, 1.0),
             (0.55, 0.55, 0.55))
        _text(cr, self.text, 6, self.height / 2 + 5,
              max_width=self.width - 12)


class RangeWidget(Widget):
    ARCHETYPE = "Range"

    def _draw(self, cr):
        mid = self.height / 2
        cr.save()
        _rgb(cr, (0.65, 0.65, 0.65))
        cr.set_line_width(3)
        cr.move_to(6, mid)
        cr.line_to(self.width - 6, mid)
        cr.stroke()
        frac = 0.5
        try:
            lo = float(self.get_prop("minimum", "0"))
            hi = float(self.get_prop("maximum", "100"))
            val = float(self.get_prop("value", "50"))
            frac = 0.0 if hi <= lo else (val - lo) / (hi - lo)
        except ValueError:
            pass
        thumb_x = 6 + frac * max(self.width - 12, 1)
        _rgb(cr, (0.92, 0.92, 0.92))
        cr.rectangle(thumb_x - 6, mid - 9, 12, 18)
        cr.fill_preserve()
        _rgb(cr, (0.45, 0.45, 0.45))
        cr.stroke()
        cr.restore()


class ListSelWidget(Widget):
    ARCHETYPE = "ListSel"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (1.0, 1.0, 1.0),
             (0.55, 0.55, 0.55))
        rows = [r for r in self.get_prop("items", "").split("|") if r]
        if not rows:
            rows = [self.text]
        y = 18
        for i, row in enumerate(rows[: max((self.height - 8) // 20, 1)]):
            if i == 0 and ("Combo" in self.kind or "DropDown" in self.kind):
                _rgb(cr, (0.85, 0.88, 0.95))
                cr.rectangle(1, 1, self.width - 2, 20)
                cr.fill()
            _text(cr, row, 6, y, size=12, max_width=self.width - 12)
            y += 20
        if "Combo" in self.kind or "DropDown" in self.kind:
            cr.save()
            _rgb(cr, (0.3, 0.3, 0.3))
            cx = self.width - 12
            cr.move_to(cx - 5, 8)
            cr.line_to(cx + 5, 8)
            cr.line_to(cx, 15)
            cr.close_path()
            cr.fill()
            cr.restore()


class ContainerWidget(Widget):
    ARCHETYPE = "Container"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (0.97, 0.97, 0.97),
             (0.6, 0.6, 0.6))
        _text(cr, self.text, 8, 14, size=12, rgb=(0.35, 0.35, 0.35),
              max_width=self.width - 16)


class ChartWidget(Widget):
    ARCHETYPE = "Chart"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (1.0, 1.0, 1.0),
             (0.55, 0.55, 0.55))
        cr.save()
        _rgb(cr, (0.75, 0.75, 0.75))
        cr.set_line_width(1)
        cr.move_to(24, 6)
        cr.line_to(24, self.height - 18)
        cr.line_to(self.width - 6, self.height - 18)
        cr.stroke()
        _rgb(cr, (0.15, 0.35, 0.75))
        cr.set_line_width(1.5)
        pts = [(30, self.height - 40), (self.width * 0.35, self.height - 55),
               (self.width * 0.6, self.height - 30),
               (self.width - 12, self.height - 48)]
        cr.move_to(*pts[0])
        for p in pts[1:]:
            cr.line_to(*p)
        cr.stroke()
        cr.restore()
        _text(cr, self.kind, 6, 14, size=11, rgb=(0.45, 0.45, 0.45),
              max_width=self.width - 12)


class IndicatorWidget(Widget):
    ARCHETYPE = "Indicator"

    def _draw(self, cr):
        _draw_panel(cr, self)


class InstrumentWidget(Widget):
    ARCHETYPE = "Instrument"

    def _draw(self, cr):
        _draw_panel(cr, self)
        # Simple gauge needle, centred.
        cx, cy = self.width / 2, self.height * 0.62
        r = min(self.width, self.height) * 0.32
        cr.save()
        _rgb(cr, (0.2, 0.2, 0.2))
        cr.set_line_width(1.5)
        cr.arc(cx, cy, r, math.pi, 2 * math.pi)
        cr.stroke()
        cr.move_to(cx, cy)
        cr.line_to(cx + r * 0.6, cy - r * 0.6)
        cr.stroke()
        cr.restore()


def _draw_panel(cr, widget):
    _box(cr, 0, 0, widget.width, widget.height, (0.96, 0.97, 0.99),
         (0.5, 0.55, 0.65))
    _text(cr, widget.kind, widget.width / 2, widget.height / 2 - 2,
          size=12, align="center", max_width=widget.width - 12)
    _text(cr, widget.text if widget.text != widget.name else "",
          widget.width / 2, widget.height / 2 + 14, size=11,
          rgb=(0.45, 0.45, 0.45), align="center",
          max_width=widget.width - 12)


class DialogWidget(Widget):
    ARCHETYPE = "Dialog"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (0.95, 0.95, 0.95),
             (0.4, 0.4, 0.4))
        cr.save()
        _rgb(cr, (0.25, 0.45, 0.75))
        cr.rectangle(1, 1, self.width - 2, 24)
        cr.fill()
        cr.restore()
        _text(cr, self.text, 8, 18, size=12, rgb=(1.0, 1.0, 1.0),
              bold=True, max_width=self.width - 16)
        bw, bh = 64, 22
        bx = self.width - bw - 10
        by = self.height - bh - 10
        if self.width > 150 and self.height > 70:
            _box(cr, bx, by, bw, bh, (0.92, 0.92, 0.92),
                 (0.45, 0.45, 0.45))
            _text(cr, "OK", bx + bw / 2, by + 16, size=12,
                  align="center")


def _draw_display(cr, widget):
    _box(cr, 0, 0, widget.width, widget.height, (1.0, 1.0, 1.0),
         (0.55, 0.55, 0.55))
    _text(cr, widget.kind, widget.width / 2, widget.height / 2 + 5,
          size=12, rgb=(0.4, 0.4, 0.4), align="center",
          max_width=widget.width - 12)


class DisplayWidget(Widget):
    ARCHETYPE = "Display"


class GraphWidget(Widget):
    ARCHETYPE = "Graph"

    def _draw(self, cr):
        ChartWidget._draw(self, cr)


class SpreadsheetWidget(Widget):
    ARCHETYPE = "Spreadsheet"

    def _draw(self, cr):
        _box(cr, 0, 0, self.width, self.height, (1.0, 1.0, 1.0),
             (0.55, 0.55, 0.55))
        cr.save()
        _rgb(cr, (0.8, 0.8, 0.8))
        cr.set_line_width(1)
        x = 48
        while x < self.width:
            cr.move_to(x, 0)
            cr.line_to(x, self.height)
            x += 48
        y = 20
        while y < self.height:
            cr.move_to(0, y)
            cr.line_to(self.width, y)
            y += 20
        cr.stroke()
        cr.restore()


ARCHETYPE_CLASSES = {
    "Button": ButtonWidget,
    "Toggle": ToggleWidget,
    "Label": LabelWidget,
    "Entry": EntryWidget,
    "Range": RangeWidget,
    "ListSel": ListSelWidget,
    "Container": ContainerWidget,
    "Chart": ChartWidget,
    "Indicator": IndicatorWidget,
    "Instrument": InstrumentWidget,
    "Dialog": DialogWidget,
    "Display": DisplayWidget,
    "Graph": GraphWidget,
    "Spreadsheet": SpreadsheetWidget,
}


# --- registry -------------------------------------------------------------
# kind (registry name) -> archetype class. Every one of the 547 palette
# kinds resolves through the palette table; unknown kinds fall back to
# the generic Display drawing so a hand-edited .fdj cannot break the
# canvas (the .fdj loader skips unknown kinds before this point).

def lookup(kind):
    """Archetype class for a registry *kind*, or None if unknown."""
    entry = _palette.find(kind)
    if entry is None:
        return None
    return ARCHETYPE_CLASSES[entry.archetype]


def create(kind, name, x=0, y=0, width=None, height=None, props=None,
           signals=None, widget_id=-1):
    """Build a widget of registry *kind*. Returns None if unknown.

    ``width``/``height`` default to the registry default size.
    """
    cls = lookup(kind)
    if cls is None:
        return None
    entry = _palette.find(kind)
    if width is None:
        width = entry.default_w
    if height is None:
        height = entry.default_h
    return cls(kind, name, x, y, width, height, props=props,
               signals=signals, widget_id=widget_id)


def is_known_kind(kind):
    return _palette.find(kind) is not None
