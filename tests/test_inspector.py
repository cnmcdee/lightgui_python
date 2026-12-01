"""Tests for lightgui.inspector (Phase 3).

Display-free logic (row specs, bulk ops, colour apply, event
handlers) runs anywhere. GTK widget tests need a display and are
skipped when Gtk cannot initialise (run them under Xvfb, :99).
"""

import unittest

from lightgui import props
from lightgui.model import Project
from lightgui.xframe import core
from lightgui.xframe import palette
from lightgui.xframe.canvas import CanvasState

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    _GTK_OK = Gtk.init_check()[0]
except Exception:
    Gtk = None
    _GTK_OK = False

# The inspector module imports fine headless (only constructing
# GTK widgets needs a display); only the Inspector class tests are
# display-gated below.
from lightgui.inspector import (
    Inspector, apply_colour, bulk_clear, bulk_match, bulk_set,
    bulk_param_names, event_handler, row_specs_for,
    set_event_handler)


def _project_with(*kinds):
    project = Project()
    widgets = [project.add_widget(kind, 10, 10, 150, 36)
               for kind in kinds]
    project.clear_selection()
    return project, widgets


class RowSpecTests(unittest.TestCase):
    def test_every_kind_produces_nonempty_grid(self):
        self.assertEqual(len(palette.PALETTE), 547)
        for entry in palette.PALETTE:
            specs = row_specs_for(entry.name)
            prop_specs = [s for s in specs if s[0] == "prop"]
            self.assertTrue(prop_specs,
                            "%s produced no prop rows" % entry.name)
            groups = [v for t, v in specs if t == "group"]
            self.assertEqual(groups[0], "Geometry")
            self.assertIn("Properties", groups)
            self.assertEqual(groups[-1], "Events")

    def test_geometry_rows_come_first(self):
        specs = row_specs_for("GtkButton")
        prop_names = [v.name for t, v in specs if t == "prop"]
        self.assertEqual(prop_names[:4],
                         ["left", "top", "width", "height"])

    def test_generic_then_custom_then_events(self):
        specs = row_specs_for("GtkButton")
        tags = [(t, v.name if t == "prop" else v) for t, v in specs]
        groups = [v for t, v in tags if t == "group"]
        self.assertEqual(groups,
                         ["Geometry", "Properties",
                          "Custom properties", "Events"])
        events = [v for t, v in specs if t == "event"]
        self.assertEqual(events, ["OnClick", "OnChange", "OnKeyPress",
                                  "OnMouseDown", "OnMouseUp",
                                  "OnMouseMove", "OnDblClick"])

    def test_kind_without_custom_props_has_no_custom_group(self):
        # Stock kinds get the generic set only in Phase 2/3.
        specs = row_specs_for("IndRSI")
        groups = [v for t, v in specs if t == "group"]
        self.assertEqual(groups, ["Geometry", "Properties", "Events"])

    def test_root_specs_are_window_rows(self):
        specs = row_specs_for(None)
        self.assertEqual(specs[0], ("group", "Window"))
        names = [v.name for t, v in specs if t == "prop"]
        self.assertEqual(names, ["title", "class_name", "width",
                                 "height", "background", "border-style",
                                 "icon", "position", "window-state"])
        self.assertFalse([s for s in specs if s[0] == "event"])

    def test_model_only_props_flagged_in_table(self):
        specs = row_specs_for("GtkButton")
        flagged = {v.name for t, v in specs
                   if t == "prop" and v.model_only}
        self.assertIn("hint", flagged)
        self.assertIn("tab-order", flagged)
        self.assertNotIn("label", flagged)
        self.assertNotIn("font-size", flagged)


class EventHandlerTests(unittest.TestCase):
    def test_event_handler_round_trip(self):
        project, (widget,) = _project_with("GtkButton")
        self.assertEqual(event_handler(widget, "OnClick"), "")
        set_event_handler(widget, "OnClick", "on_button_click")
        self.assertEqual(event_handler(widget, "OnClick"),
                         "on_button_click")
        self.assertIn("OnClick=on_button_click", widget.signals)
        set_event_handler(widget, "OnClick", "  ")
        self.assertEqual(event_handler(widget, "OnClick"), "")
        self.assertNotIn("OnClick=on_button_click", widget.signals)

    def test_events_do_not_clobber_each_other(self):
        project, (widget,) = _project_with("GtkButton")
        set_event_handler(widget, "OnClick", "a")
        set_event_handler(widget, "OnDblClick", "b")
        self.assertEqual(event_handler(widget, "OnClick"), "a")
        self.assertEqual(event_handler(widget, "OnDblClick"), "b")


class BulkTests(unittest.TestCase):
    def setUp(self):
        self.project, self.widgets = _project_with(
            "GtkButton", "GtkLabel", "GtkButton")
        self.button1, self.label, self.button2 = self.widgets

    def test_bulk_match_modes(self):
        self.project.select(self.button1.id)
        self.assertTrue(bulk_match(self.button1, self.project, "all"))
        self.assertTrue(bulk_match(self.button1, self.project,
                                   "selected"))
        self.assertFalse(bulk_match(self.label, self.project,
                                    "selected"))
        self.assertTrue(bulk_match(self.button1, self.project,
                                   "filtered", "butt"))
        self.assertFalse(bulk_match(self.label, self.project,
                                    "filtered", "butt"))
        self.assertTrue(bulk_match(self.label, self.project,
                                   "filtered", "GtkLabel_001"))
        self.assertTrue(bulk_match(self.label, self.project,
                                   "filtered", ""))

    def test_bulk_set_all(self):
        count = bulk_set(self.project, "label", "Bulk", "all")
        self.assertEqual(count, 3)
        for widget in self.widgets:
            self.assertEqual(widget.get_prop("label"), "Bulk")

    def test_bulk_set_selected_only(self):
        self.project.select(self.label.id)
        count = bulk_set(self.project, "label", "Sel", "selected")
        self.assertEqual(count, 1)
        self.assertEqual(self.label.get_prop("label"), "Sel")
        self.assertNotEqual(self.button1.get_prop("label"), "Sel")

    def test_bulk_set_filtered(self):
        count = bulk_set(self.project, "label", "Filt", "filtered",
                         "Button")
        self.assertEqual(count, 2)
        self.assertEqual(self.button1.get_prop("label"), "Filt")
        self.assertEqual(self.button2.get_prop("label"), "Filt")
        self.assertNotEqual(self.label.get_prop("label"), "Filt")

    def test_bulk_set_skips_unsupported_props(self):
        # "items" is not in the Button/Label tables.
        count = bulk_set(self.project, "items", "a|b", "all")
        self.assertEqual(count, 0)

    def test_bulk_set_invalid_value_raises(self):
        with self.assertRaises(ValueError):
            bulk_set(self.project, "font-size", "not-a-number", "all")

    def test_bulk_clear_restores_default(self):
        bulk_set(self.project, "label", "Temp", "all")
        count = bulk_clear(self.project, "label")
        self.assertEqual(count, 3)
        for widget in self.widgets:
            self.assertNotIn("label", widget.props)
        self.assertEqual(bulk_clear(self.project, "label"), 0)

    def test_bulk_clear_geometry_resets_to_default(self):
        self.button1.set_prop("width", 250)
        count = bulk_clear(self.project, "width")
        self.assertEqual(count, 3)
        self.assertEqual(self.button1.width, 100)

    def test_bulk_param_names_cover_tables(self):
        names = bulk_param_names()
        self.assertIn("label", names)
        self.assertIn("font-name", names)
        self.assertIn("background", names)
        self.assertEqual(names, sorted(names))


class ApplyColourTests(unittest.TestCase):
    def test_apply_to_selected_widget(self):
        project, (widget,) = _project_with("GtkButton")
        project.select(widget.id)
        self.assertTrue(apply_colour(project, "#ff0000", "background"))
        self.assertEqual(widget.get_prop("background"), "#ff0000")

    def test_apply_to_window_background_when_none_selected(self):
        project, _ = _project_with("GtkButton")
        self.assertTrue(apply_colour(project, "#00ff00", "background"))
        self.assertEqual(project.background, "#00ff00")

    def test_foreground_needs_a_widget(self):
        project, _ = _project_with("GtkButton")
        self.assertFalse(apply_colour(project, "#0000ff", "foreground"))
        self.assertEqual(project.background, "")

    def test_invalid_colour_ignored(self):
        project, (widget,) = _project_with("GtkButton")
        project.select(widget.id)
        self.assertFalse(apply_colour(project, "not-a-colour",
                                      "background"))
        self.assertEqual(widget.get_prop("background"), "")


@unittest.skipUnless(_GTK_OK, "needs a display (run under Xvfb :99)")
class InspectorGtkTests(unittest.TestCase):
    def setUp(self):
        self.project, self.widgets = _project_with("GtkButton")
        self.button = self.widgets[0]
        self.project.select(self.button.id)
        self.inspector = Inspector(self.project)

    def tearDown(self):
        self.inspector.window.destroy()
        while Gtk.events_pending():
            Gtk.main_iteration()

    def test_window_title_and_root_header(self):
        self.assertEqual(self.inspector.window.get_title(),
                         "LightGUI — Object Inspector")
        self.project.clear_selection()
        self.inspector.refresh()
        self.assertEqual(self.inspector.selected_label.get_text(),
                         "Window (Root)")
        self.assertIn("title", self.inspector.rows)
        self.assertIn("background", self.inspector.rows)

    def test_selected_header_shows_name_and_kind(self):
        self.assertEqual(self.inspector.selected_label.get_text(),
                         "GtkButton_001 (Button)")

    def test_rows_expand_to_fill_panel_width(self):
        # The b96e545/29751be fix: every grid control hexpands.
        self.assertTrue(self.inspector.controls)
        for control in self.inspector.controls:
            self.assertTrue(control.get_hexpand(),
                            "%r does not hexpand" % (control,))
        self.assertTrue(self.inspector.grid.get_hexpand())

    def test_all_rows_present_for_button(self):
        for name in ("left", "top", "width", "height", "name",
                     "label", "background", "font-name", "font-size",
                     "font-bold", "enabled"):
            self.assertIn(name, self.inspector.rows, name)
        for event in ("OnClick", "OnChange", "OnKeyPress",
                      "OnMouseDown", "OnMouseUp", "OnMouseMove",
                      "OnDblClick"):
            self.assertIn(event, self.inspector.event_rows, event)

    def test_model_only_row_is_flagged(self):
        labels = [c for c in self.inspector.grid.get_children()
                  if isinstance(c, Gtk.Label)]
        texts = [label.get_text() for label in labels]
        self.assertTrue(any(t.endswith(" *") for t in texts),
                        "no model-only row flagged: %r" % (texts,))

    def test_editing_label_row_live_applies(self):
        entry = self.inspector.entry_for("label")
        entry.set_text("Hello Inspector")
        self.assertEqual(self.button.get_prop("label"),
                         "Hello Inspector")
        self.assertTrue(self.button.dirty)

    def test_geometry_spin_live_applies(self):
        spin = self.inspector.editor_for("left")
        self.assertIsInstance(spin, Gtk.SpinButton)
        spin.set_value(42)
        self.assertEqual(self.button.x, 42)
        spin = self.inspector.editor_for("width")
        spin.set_value(200)
        self.assertEqual(self.button.width, 200)

    def test_bool_and_enum_rows_live_apply(self):
        check = self.inspector.editor_for("enabled")
        check.set_active(False)
        self.assertEqual(self.button.get_prop("enabled"), "false")
        combo = self.inspector.editor_for("align")
        self.assertIsInstance(combo, Gtk.ComboBoxText)
        combo.set_active(1)
        self.assertEqual(self.button.get_prop("align"), "1")

    def test_font_picker_button_and_dialog(self):
        editor = self.inspector.editor_for("font-name")
        buttons = [c for c in editor.get_children()
                   if isinstance(c, Gtk.Button)]
        self.assertEqual(len(buttons), 1)
        self.assertEqual(buttons[0].get_label(), "Pick…")
        dialog = self.inspector.make_font_dialog("Sans")
        self.assertIsInstance(dialog, Gtk.FontChooserDialog)
        dialog.destroy()

    def test_font_size_spin_has_steppers(self):
        spin = self.inspector.editor_for("font-size")
        self.assertIsInstance(spin, Gtk.SpinButton)
        spin.set_value(20)
        self.assertEqual(self.button.get_prop("font-size"), "20")

    def test_event_row_stores_handler(self):
        entry = self.inspector.event_rows["OnClick"]
        entry.set_text("on_button_click")
        self.assertEqual(event_handler(self.button, "OnClick"),
                         "on_button_click")

    def test_selection_change_refresh_swaps_rows(self):
        state = CanvasState(self.project)
        state.on_selection_change = self.inspector.refresh
        self.assertNotIn("wrap", self.inspector.rows)
        label = self.project.add_widget("GtkLabel", 300, 10, 180, 30)
        state.select(label.id)
        self.assertEqual(self.inspector.selected_label.get_text(),
                         "GtkLabel_001 (Label)")
        self.assertIn("wrap", self.inspector.rows)
        state.key("Escape")
        self.assertEqual(self.inspector.selected_label.get_text(),
                         "Window (Root)")

    def test_programmatic_resize_refreshes_geometry_rows(self):
        # Phase 7 fix B: resize without a selection change must
        # update the geometry spins (they used to lag until the
        # next selection). No rebuild: the same editor widgets stay
        # in place, so focus is never stolen.
        state = CanvasState(self.project)
        state._wire(self.button)
        state.on_selection_change = self.inspector.refresh
        state.on_bounds_change = self.inspector.refresh_geometry
        state.select(self.button.id)  # primes selection/bounds memory
        width_spin = self.inspector.editor_for("width")
        height_spin = self.inspector.editor_for("height")
        label_entry = self.inspector.entry_for("label")
        self.button.resize_to(260, 60)
        self.assertEqual(width_spin.get_value(), 260)
        self.assertEqual(height_spin.get_value(), 60)
        self.assertIs(self.inspector.editor_for("width"), width_spin)
        self.assertIs(self.inspector.entry_for("label"), label_entry)
        # A spin edit still live-applies afterwards.
        width_spin.set_value(200)
        self.assertEqual(self.button.width, 200)

    def test_refresh_geometry_is_noop_without_selection(self):
        self.project.clear_selection()
        self.inspector.refresh()
        self.inspector.refresh_geometry()  # root rows: must not raise

    def test_bulk_buttons_apply_to_right_widgets(self):
        label = self.project.add_widget("GtkLabel", 300, 10, 180, 30)
        self.project.clear_selection()
        self.inspector.refresh()
        child = self.inspector.bulk_param.get_child()
        child.set_text("label")
        self.inspector.bulk_value.set_text("Bulked")
        self.inspector.bulk_buttons["all"].clicked()
        self.assertEqual(self.button.get_prop("label"), "Bulked")
        self.assertEqual(label.get_prop("label"), "Bulked")
        self.inspector.bulk_value.set_text("Cleared?")
        self.inspector.bulk_buttons["clear"].clicked()
        self.assertNotIn("label", self.button.props)

    def test_colour_swatch_applies_to_selected_widget(self):
        self.project.select(self.button.id)
        self.inspector.refresh()
        self.inspector.colour_swatches["#ff0000"].clicked()
        self.assertEqual(self.button.get_prop("background"), "#ff0000")

    def test_colour_swatch_applies_to_window_when_none_selected(self):
        self.project.clear_selection()
        self.inspector.refresh()
        self.inspector.colour_swatches["#0000ff"].clicked()
        self.assertEqual(self.project.background, "#0000ff")

    def test_spot_check_grids_for_representative_kinds(self):
        for kind in ("GtkLabel", "GtkEntry", "GtkComboBox",
                     "GtkCalendar", "GtkCheckButton", "GtkTextView",
                     "GtkScale", "GtkNotebook", "GtkImage",
                     "GtkProgressBar"):
            widget = self.project.add_widget(kind, 10, 10)
            self.project.select(widget.id)
            self.inspector.refresh()
            self.assertTrue(self.inspector.controls,
                            "%s built no rows" % kind)
            for control in self.inspector.controls:
                self.assertTrue(control.get_hexpand())
            self.project.remove_widget(widget.id)
        self.project.clear_selection()
        self.inspector.refresh()


if __name__ == "__main__":
    unittest.main()
