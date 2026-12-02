"""Tests for lightgui.generator (Phase 4).

Display-free except the generated-script run test, which needs a
display and is skipped when Gtk cannot initialise (run under Xvfb).
"""

import os
import subprocess
import sys
import tempfile
import unittest

from lightgui import generator
from lightgui.inspector import set_event_handler
from lightgui.model import Project

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    _GTK_OK = Gtk.init_check()[0]
except Exception:
    Gtk = None
    _GTK_OK = False

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sample_project():
    project = Project(title="Demo", class_name="DemoWindow")
    button = project.add_widget("GtkButton", 10, 10, 150, 36)
    button.set_prop("background", "#ff0000")
    button.set_prop("font-size", "16")
    button.set_prop("hint", "press me")
    button.set_prop("tag", "7")
    button.set_prop("anchor-right", "true")
    set_event_handler(button, "OnClick", "on_button_clicked")
    set_event_handler(button, "OnChange", "on_button_changed")
    label = project.add_widget("GtkLabel", 10, 60, 200, 30)
    label.set_prop("label", "Hello")
    entry = project.add_widget("GtkEntry", 10, 100, 200, 30)
    entry.set_prop("enabled", "false")
    return project, button, label, entry


class GeneratorTests(unittest.TestCase):
    def test_deterministic_generate_twice_byte_identical(self):
        project, _, _, _ = _sample_project()
        self.assertEqual(generator.generate(project),
                         generator.generate(project))

    def test_imports_and_window(self):
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn("from lightgui.xframe.core import create",
                      text)
        self.assertIn("Gtk.Window(title='Demo')", text)
        self.assertIn("window.set_default_size(800, 600)", text)

    def test_widget_creation_and_props(self):
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn(
            "widget = create('GtkButton', 'GtkButton_001', 10, 10, "
            "150, 36)", text)
        self.assertIn("widget.set_prop('background', '#ff0000')", text)
        # Per-widget Font (Flag 2): a custom size is emitted.
        self.assertIn("widget.set_prop('font-size', '16')", text)
        # Disabled widget: enabled=false is emitted.
        self.assertIn("widget.set_prop('enabled', 'false')", text)
        # Default-valued props are not emitted.
        self.assertNotIn("set_prop('visible'", text)

    def test_model_only_props_are_comments(self):
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn("NOTE (model-only, no XFrame setter)", text)
        self.assertIn("hint='press me'", text)
        self.assertIn("tag='7'", text)
        # Anchor props are carried by the anchors table (as bools),
        # not by set_prop calls or model-only comments.
        self.assertNotIn("anchor-right", text)

    def test_anchors_handler(self):
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn("def _apply_anchors(widgets, width, height):",
                      text)
        # Button anchored left+right: width stretches.
        self.assertIn("'GtkButton_001': (True, True, True, False, "
                      "10, 10, 150, 36)", text)
        # Label anchored top+left only: no stretch.
        self.assertIn("'GtkLabel_001': (True, True, False, False, "
                      "10, 60, 200, 30)", text)
        self.assertIn("widget.resize_to(w, h)", text)

    def test_align_maps_to_anchors(self):
        project = Project()
        widget = project.add_widget("GtkButton", 10, 10, 150, 36)
        widget.set_prop("align", "1")  # Top -> top+left+right
        self.assertEqual(generator.effective_anchors(widget),
                         (True, True, True, False))
        widget.set_prop("align", "5")  # Client -> all four
        self.assertEqual(generator.effective_anchors(widget),
                         (True, True, True, True))
        widget.set_prop("align", "0")
        self.assertEqual(generator.effective_anchors(widget),
                         (True, True, False, False))

    def test_event_stubs_and_wiring(self):
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn("def on_GtkButton_001_OnClick(widget):", text)
        self.assertIn("def on_GtkButton_001_OnChange(widget):", text)
        # OnClick is wired; OnChange gets a stub + a no-wiring note.
        self.assertIn("('GtkButton_001', 'OnClick'): "
                      "on_GtkButton_001_OnClick,", text)
        self.assertNotIn("('GtkButton_001', 'OnChange')", text)
        self.assertIn("NOTE: OnChange has no runtime wiring", text)

    def test_task4_release_goes_to_pressed_widget(self):
        """Task 4: the generated app tracks _PRESSED on ButtonPress and
        dispatches OnMouseUp to it on ButtonRelease, so a release over
        another widget does not fire that widget's handler."""
        project, _, _, _ = _sample_project()
        text = generator.generate(project)
        self.assertIn("_PRESSED = [None]", text)
        self.assertIn("def _dispatch_to(widget, event):", text)
        self.assertIn("_PRESSED[0] = _hit_widget(_WIDGETS, event.x, event.y)",
                      text)
        self.assertIn("widget = _PRESSED[0]", text)
        self.assertIn('_dispatch_to(widget, "OnMouseUp")', text)
        # Release must NOT dispatch by hit-testing the release point.
        self.assertNotIn('_dispatch(_WIDGETS, event.x, event.y, "OnMouseUp")',
                         text)
        compile(text, "<generated>", "exec")

    def test_menubar(self):
        project = Project()
        project.menubar = "File: New | Open | - | Quit\nHelp: About"
        text = generator.generate(project)
        self.assertIn("menubar = Gtk.MenuBar()", text)
        self.assertIn("def on_menubar_activate_File():", text)
        self.assertIn("def on_menubar_activate_Help():", text)
        self.assertIn("Gtk.MenuItem(label='New')", text)
        # Separators have no XFrame equivalent and are dropped.
        self.assertNotIn("label='-'", text)

    def test_empty_project_generates(self):
        text = generator.generate(Project())
        self.assertIn("with 0 widget(s)", text)
        self.assertIn("def _build_widgets():", text)
        compile(text, "<generated>", "exec")

    def test_generated_code_compiles(self):
        project, _, _, _ = _sample_project()
        compile(generator.generate(project), "<generated>", "exec")

    def test_sanitize_ident(self):
        self.assertEqual(generator.sanitize_ident("My Window!"), "My_Window_")
        self.assertEqual(generator.sanitize_ident("9lives"), "_9lives")
        self.assertEqual(generator.sanitize_ident(""), "widget")

    def test_default_filename(self):
        project = Project(class_name="MyWindow")
        self.assertEqual(generator.default_filename(project),
                         "MyWindow.py")

    def test_parse_menubar(self):
        self.assertEqual(
            generator.parse_menubar("File: New | Open\nHelp: About"),
            [("File", ["New", "Open"]), ("Help", ["About"])])
        self.assertEqual(generator.parse_menubar(""), [])
        self.assertEqual(generator.parse_menubar("File: - | Quit"),
                         [("File", ["Quit"])])

    @unittest.skipUnless(_GTK_OK and os.environ.get("DISPLAY"),
                         "needs a display (run under Xvfb)")
    def test_generated_script_runs_under_xvfb(self):
        project, _, _, _ = _sample_project()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "DemoWindow.py")
            generator.generate_to_file(project, path)
            env = dict(os.environ)
            env["PYTHONPATH"] = REPO + os.pathsep + \
                env.get("PYTHONPATH", "")
            proc = subprocess.Popen(
                [sys.executable, path], env=env,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                import time
                time.sleep(2)
                self.assertIsNone(proc.poll(),
                                  "generated script exited early")
                shot = os.path.join(folder, "shot.png")
                subprocess.run(["import", "-window", "root", shot],
                               check=False, timeout=15)
                self.assertTrue(os.path.isfile(shot))
                # A real window was drawn: the screenshot is not blank.
                self.assertGreater(os.path.getsize(shot), 5000)
            finally:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
