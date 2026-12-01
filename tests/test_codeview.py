"""Tests for lightgui.codeview (Phase 4).

Pure helpers (tokenize, fold regions) run anywhere. GTK widget
tests need a display and are skipped when Gtk cannot initialise
(run them under Xvfb, :99).
"""

import os
import tempfile
import types
import unittest

from lightgui.codeview import (
    CodeView, CodeWindow, THEMES, compute_fold_regions,
    hidden_lines, tokenize_python)

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    _GTK_OK = Gtk.init_check()[0]
except Exception:
    Gtk = None
    _GTK_OK = False

SAMPLE = '''#!/usr/bin/env python3
"""Module docstring."""


def greet(name):
    # Say hello.
    if name:
        print("hello %s" % name)
    return 42


class Widget:
    def draw(self):
        pass
'''


class TokenizeTests(unittest.TestCase):
    def test_keywords_strings_comments_numbers(self):
        text = "def f(x):  # comment\n    return \"s\" + 42\n"
        kinds = {text[s:e]: k for s, e, k in tokenize_python(text)}
        self.assertEqual(kinds.get("def"), "keyword")
        self.assertEqual(kinds.get("return"), "keyword")
        self.assertEqual(kinds.get("# comment"), "comment")
        self.assertEqual(kinds.get('"s"'), "string")
        self.assertEqual(kinds.get("42"), "number")

    def test_decorator_and_builtin(self):
        text = "@property\ndef f(self):\n    return None\n"
        kinds = {text[s:e]: k for s, e, k in tokenize_python(text)}
        self.assertEqual(kinds.get("@property"), "decorator")
        self.assertEqual(kinds.get("None"), "builtin")
        self.assertEqual(kinds.get("self"), "builtin")

    def test_triple_quoted_string(self):
        text = 'x = """a\nb # not a comment\n""" + 1\n'
        spans = tokenize_python(text)
        kinds = {text[s:e]: k for s, e, k in spans}
        self.assertTrue(any(k == "string" and '"""a\nb # not a comment'
                            in t for t, k in kinds.items()))
        self.assertNotIn("# not a comment",
                         [t for t, k in kinds.items()
                          if k == "comment"])

    def test_spans_do_not_overlap(self):
        spans = tokenize_python(SAMPLE)
        for (s1, e1, _), (s2, _e2, _) in zip(spans, spans[1:]):
            self.assertLessEqual(e1, s2)


class FoldTests(unittest.TestCase):
    def test_block_regions(self):
        regions = compute_fold_regions(SAMPLE.split("\n"))
        # def greet (line 4) folds to line 8 (return 42); class
        # Widget (line 11) folds to line 13; if (line 6) folds to 7.
        self.assertIn((4, 8), regions)
        self.assertIn((11, 13), regions)
        self.assertIn((6, 7), regions)

    def test_no_region_without_body(self):
        self.assertEqual(compute_fold_regions(["def f():", "x = 1"]),
                         [])

    def test_hidden_lines(self):
        regions = [(4, 7), (10, 12)]
        self.assertEqual(hidden_lines(regions, {4}), {5, 6, 7})
        self.assertEqual(hidden_lines(regions, set()), set())
        self.assertEqual(hidden_lines(regions, {4, 10}),
                         {5, 6, 7, 11, 12})


class CodeViewTests(unittest.TestCase):
    def setUp(self):
        if not _GTK_OK:
            self.skipTest("needs a display (run under Xvfb)")

    def test_monokai_theme_is_default(self):
        view = CodeView()
        self.assertEqual(view.theme_name, "Monokai")
        self.assertEqual(view.theme()["background"], "#272822")
        self.assertEqual(view.theme()["foreground"], "#f8f8f2")
        self.assertEqual(set(THEMES), {
            "Light", "Dark", "Monokai", "Solarized Dark", "Dracula"})

    def test_gutter_is_outside_the_scroller(self):
        """Regression test for the C 2b0acc2 bug class: the gutter must
        not live inside the horizontal scroller, or a click scrolls
        it off-screen."""
        view = CodeView()
        self.assertIs(view.gutter.get_parent(), view)
        self.assertIs(view.scrolled.get_parent(), view)
        self.assertIsNot(view.gutter.get_parent(), view.scrolled)
        # The gutter is not a descendant of the scroller at any depth.
        parent = view.gutter.get_parent()
        while parent is not None:
            self.assertIsNot(parent, view.scrolled)
            parent = parent.get_parent()

    def test_gutter_stays_after_horizontal_scroll_and_click(self):
        """The 2b0acc2 regression, end to end: scroll the code far
        right, click into it, and the gutter must still be visible
        at the left edge."""
        window = Gtk.Window()
        view = CodeView()
        view.set_text("x = '" + "a" * 400 + "'\n" + SAMPLE)
        window.add(view)
        window.show_all()
        while Gtk.events_pending():
            Gtk.main_iteration()
        hadj = view.scrolled.get_hadjustment()
        hadj.set_value(hadj.get_upper())
        while Gtk.events_pending():
            Gtk.main_iteration()
        # Click into the code: move the cursor there.
        view.view.grab_focus()
        buf = view.buffer
        buf.place_cursor(buf.get_iter_at_offset(10))
        while Gtk.events_pending():
            Gtk.main_iteration()
        self.assertTrue(view.gutter.get_visible())
        self.assertEqual(view.gutter.get_allocation().x, 0)
        self.assertGreater(view.gutter.get_allocation().width, 20)
        window.destroy()

    def test_gutter_click_toggles_fold(self):
        window = Gtk.Window()
        view = CodeView()
        view.set_text(SAMPLE)
        window.add(view)
        window.show_all()
        while Gtk.events_pending():
            Gtk.main_iteration()
        self.assertTrue(view.region_starts_at(4))
        # Click the gutter on the `def greet` line: find its y from
        # the text view's own line positions.
        rect = view.view.get_iter_location(view.buffer.get_iter_at_line(4))
        event = types.SimpleNamespace(button=1, y=float(rect.y + 2))
        self.assertTrue(view._on_gutter_press(view.gutter, event))
        self.assertTrue(view.is_folded(4))
        self.assertIn(5, hidden_lines(view._regions, view.folded))
        self.assertTrue(view._on_gutter_press(view.gutter, event))
        self.assertFalse(view.is_folded(4))
        window.destroy()

    def test_dirty_tracking_and_save(self):
        view = CodeView()
        view.set_text("x = 1\n", path=None)
        self.assertFalse(view.is_dirty)
        view.buffer.insert(view.buffer.get_end_iter(), "y = 2\n")
        while Gtk.events_pending():
            Gtk.main_iteration()
        self.assertTrue(view.is_dirty)
        # No path yet: save() refuses (caller opens Save As).
        self.assertFalse(view.save())
        with tempfile.NamedTemporaryFile(
                "w", suffix=".py", delete=False) as handle:
            path = handle.name
        try:
            self.assertTrue(view.save_as(path))
            self.assertFalse(view.is_dirty)
            self.assertEqual(open(path).read(), "x = 1\ny = 2\n")
        finally:
            os.unlink(path)

    def test_set_text_clears_dirty(self):
        view = CodeView()
        view.set_text("a = 1\n")
        view.buffer.insert(view.buffer.get_end_iter(), "b = 2\n")
        self.assertTrue(view.is_dirty)
        view.set_text("c = 3\n")
        self.assertFalse(view.is_dirty)
        self.assertEqual(view.get_text(), "c = 3\n")

    def test_highlighting_applies_tags(self):
        view = CodeView()
        view.set_text("def f():\n    return 1  # note\n")
        view.refresh_now()
        buf = view.buffer
        tag = buf.get_tag_table().lookup("theme-keyword")
        start = buf.get_iter_at_offset(0)
        end = buf.get_iter_at_offset(3)
        self.assertTrue(start.has_tag(tag) or
                        buf.get_iter_at_offset(0).has_tag(tag))
        self.assertTrue(buf.get_iter_at_offset(0).has_tag(tag))
        self.assertFalse(buf.get_iter_at_offset(10).has_tag(tag))


class CodeWindowTests(unittest.TestCase):
    def setUp(self):
        if not _GTK_OK:
            self.skipTest("needs a display (run under Xvfb)")

    def test_show_generated_and_dirty_kept(self):
        window = CodeWindow()
        self.assertTrue(window.show_generated("x = 1\n"))
        view = window.generated_view
        self.assertIsNotNone(view)
        self.assertEqual(view.get_text(), "x = 1\n")
        # Hand edit: dirty tab keeps its edits on the next Generate.
        view.buffer.insert(view.buffer.get_end_iter(), "y = 2\n")
        self.assertTrue(view.is_dirty)
        self.assertFalse(window.show_generated("x = 9\n"))
        self.assertEqual(view.get_text(), "x = 1\ny = 2\n")
        # After saving, Generate overwrites again.
        with tempfile.NamedTemporaryFile(
                "w", suffix=".py", delete=False) as handle:
            path = handle.name
        try:
            self.assertTrue(view.save_as(path))
            self.assertTrue(window.show_generated("x = 9\n", path))
            self.assertEqual(view.get_text(), "x = 9\n")
        finally:
            os.unlink(path)
        window.window.destroy()

    def test_open_file_switches_to_existing_tab(self):
        window = CodeWindow()
        with tempfile.NamedTemporaryFile(
                "w", suffix=".py", delete=False) as handle:
            handle.write("hello = 1\n")
            path = handle.name
        try:
            first = window.open_file(path)
            second = window.open_file(path)
            self.assertIs(first, second)
            self.assertEqual(window.notebook.get_n_pages(), 1)
            self.assertIsNone(window.open_file(path + ".missing"))
        finally:
            os.unlink(path)
        window.window.destroy()

    def test_close_last_tab_clears_instead(self):
        window = CodeWindow()
        view = window.new_tab("Code", "x = 1\n")
        self.assertTrue(window.close_tab(view))
        self.assertEqual(window.notebook.get_n_pages(), 1)
        self.assertEqual(view.get_text(), "")
        window.window.destroy()


if __name__ == "__main__":
    unittest.main()
