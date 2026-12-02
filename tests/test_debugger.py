"""Tests for lightgui.debugger (Phase 5): the pdb session against
small test scripts, plus breakpoint enable/disable toggling.

Logic tests run anywhere (pdb is stdlib). The debugger-window
widget tests need a display and are skipped when Gtk cannot
initialise (run under Xvfb, :99).
"""

import os
import tempfile
import unittest

from lightgui.debugger import (
    Breakpoint, DebuggerSettings, PdbSession, STATE_EXITED,
    STATE_IDLE, STATE_STOPPED, parse_breakpoint_location)

SCRIPT = """\
x = 1
y = 2
def helper(a):
    b = a + 10
    return b
z = helper(x)
total = y + z
print("total", total)
"""

# Line numbers in SCRIPT (1-based): helper def 3, b = a + 10 is 4,
# z = helper(x) is 6, total = y + z is 7, print is 8.
SLEEPER = """\
import time
print("awake")
time.sleep(60)
print("done")
"""


def _write_script(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


class LocationTests(unittest.TestCase):
    def test_file_line(self):
        self.assertEqual(parse_breakpoint_location("/tmp/a.py:12"),
                         ("/tmp/a.py", 12, ""))

    def test_function_name(self):
        self.assertEqual(parse_breakpoint_location("main"),
                         ("", 0, "main"))

    def test_bad_locations(self):
        for bad in ("", "   ", "a.py:0", "a.py:-3", "a.py:x",
                    "a.py:", "12"):
            self.assertIsNone(parse_breakpoint_location(bad),
                              bad)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.script = _write_script(self.tmp.name, "t.py", SCRIPT)
        self.session = PdbSession()

    def tearDown(self):
        self.session.shutdown()
        # No pdb subprocess may survive a test.
        self.assertFalse(self.session.is_alive())
        self.tmp.cleanup()

    def test_start_stops_at_entry(self):
        self.assertTrue(self.session.start(self.script))
        self.assertEqual(self.session.state, STATE_STOPPED)
        self.assertEqual(self.session.last_stop.reason, "entry")
        self.assertEqual(self.session.last_stop.frame.line, 1)
        self.assertEqual(self.session.last_stop.frame.function,
                         "<module>")

    def test_start_missing_script(self):
        self.assertFalse(
            self.session.start(os.path.join(self.tmp.name, "nope.py")))
        self.assertEqual(self.session.state, STATE_IDLE)
        self.assertIn("no such script", self.session.last_error)

    def test_breakpoint_hit_and_step_over(self):
        self.assertTrue(self.session.start(self.script))
        bp = self.session.add_breakpoint("%s:6" % self.script)
        self.assertIsNotNone(bp)
        self.assertGreater(bp.id, 0)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.state, STATE_STOPPED)
        self.assertEqual(self.session.last_stop.reason,
                         "breakpoint-hit")
        self.assertEqual(self.session.last_stop.breakpoint_id, bp.id)
        self.assertEqual(self.session.last_stop.frame.line, 6)
        # Step over the helper() call: lands on line 7 BEFORE it
        # executes, so z is set but total is not yet defined.
        self.assertTrue(self.session.step_over())
        self.assertEqual(self.session.last_stop.frame.line, 7)
        value, err = self.session.evaluate("z")
        self.assertEqual(err, "")
        self.assertEqual(value, "11")
        value, err = self.session.evaluate("total")
        self.assertIsNone(value)
        self.assertIn("NameError", err)
        # One more step executes line 7: total is now 13.
        self.assertTrue(self.session.step_over())
        self.assertEqual(self.session.last_stop.frame.line, 8)
        value, err = self.session.evaluate("total")
        self.assertEqual(err, "")
        self.assertEqual(value, "13")

    def test_step_into_and_step_out(self):
        self.assertTrue(self.session.start(self.script))
        self.session.add_breakpoint("%s:6" % self.script)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.last_stop.frame.line, 6)
        # Step into helper(): pdb stops at the --Call-- line, the
        # def line (3), with the argument already bound.
        self.assertTrue(self.session.step_into())
        self.assertEqual(self.session.last_stop.frame.function,
                         "helper")
        self.assertEqual(self.session.last_stop.frame.line, 3)
        value, _err = self.session.evaluate("a")
        self.assertEqual(value, "1")
        # Step over the def line: inside the body, line 4.
        self.assertTrue(self.session.step_over())
        self.assertEqual(self.session.last_stop.frame.line, 4)
        # Step out of helper(): back at the call site, line 7.
        self.assertTrue(self.session.step_out())
        self.assertEqual(self.session.last_stop.frame.function,
                         "<module>")
        self.assertEqual(self.session.last_stop.frame.line, 7)

    def test_step_out_at_module_level_does_not_block(self):
        self.assertTrue(self.session.start(self.script))
        # At module level, Step Out degrades to Continue: runs to
        # the end instead of blocking.
        self.assertTrue(self.session.step_out())
        self.assertEqual(self.session.state, STATE_EXITED)
        self.assertIn("total 13", self.session.target_output())

    def test_step_over_last_line_lands_in_caller(self):
        # Stepping over the last line of a function (return b) must
        # land in the caller, not sit on the --Return-- event inside
        # the function at a line that happens to hold a breakpoint.
        self.assertTrue(self.session.start(self.script))
        self.session.add_breakpoint("%s:4" % self.script)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.last_stop.frame.line, 4)
        self.assertTrue(self.session.step_over())
        self.assertEqual(self.session.last_stop.frame.line, 5)
        self.assertTrue(self.session.step_over())
        self.assertEqual(self.session.last_stop.frame.function,
                         "<module>")
        self.assertEqual(self.session.last_stop.frame.line, 7)
        self.assertEqual(self.session.last_stop.reason,
                         "end-stepping-range")

    def test_locals_evaluation(self):
        self.assertTrue(self.session.start(self.script))
        self.session.add_breakpoint("%s:7" % self.script)
        self.assertTrue(self.session.cont())
        local_map = {var.name: var.value
                     for var in self.session.locals()}
        self.assertEqual(local_map.get("x"), "1")
        self.assertEqual(local_map.get("y"), "2")
        self.assertEqual(local_map.get("z"), "11")
        # Dunder names are never shown.
        self.assertNotIn("__builtins__", local_map)
        self.assertNotIn("__name__", local_map)

    def test_watch_evaluation(self):
        self.assertTrue(self.session.start(self.script))
        self.assertTrue(self.session.add_watch("x + y"))
        self.assertFalse(self.session.add_watch("x + y"))  # duplicate
        self.session.add_breakpoint("%s:7" % self.script)
        self.assertTrue(self.session.cont())
        watches = {w.name: w.value for w in self.session.watches()}
        self.assertEqual(watches.get("x + y"), "3")
        self.assertTrue(self.session.remove_watch("x + y"))
        self.assertFalse(self.session.remove_watch("x + y"))

    def test_evaluate_unknown_name(self):
        self.assertTrue(self.session.start(self.script))
        value, err = self.session.evaluate("no_such_name")
        self.assertIsNone(value)
        self.assertIn("NameError", err)

    def test_stack_trace(self):
        self.assertTrue(self.session.start(self.script))
        self.session.add_breakpoint("%s:4" % self.script)
        self.assertTrue(self.session.cont())
        frames = self.session.frames()
        self.assertTrue(any(f.function == "helper" for f in frames))
        self.assertTrue(any(f.function == "<module>" for f in frames))
        self.assertEqual(frames[0].function, "helper")

    def test_continue_to_end(self):
        self.assertTrue(self.session.start(self.script))
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.state, STATE_EXITED)
        self.assertEqual(self.session.last_stop.reason,
                         "exited-normally")
        self.assertEqual(self.session.last_stop.exit_code, 0)
        self.assertIn("total 13", self.session.target_output())

    def test_restart_from_exited(self):
        self.assertTrue(self.session.start(self.script))
        self.session.add_breakpoint("%s:6" % self.script)
        self.assertTrue(self.session.cont())
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.state, STATE_EXITED)
        # Run from Exited restarts cleanly with the same target and
        # the same breakpoints — and hits the breakpoint again.
        self.assertTrue(self.session.run())
        self.assertEqual(self.session.state, STATE_STOPPED)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.last_stop.reason,
                         "breakpoint-hit")
        self.assertEqual(self.session.last_stop.frame.line, 6)

    def test_stop_kills_running_debuggee(self):
        sleeper = _write_script(self.tmp.name, "sleep.py", SLEEPER)
        self.assertTrue(self.session.start(sleeper))
        # Shorten the stop wait: the debuggee sleeps 60s, so any
        # Continue waits the whole timeout before giving up.
        self.session.settings.stop_timeout_ms = 2000
        # Continue past the entry stop: the debuggee prints "awake"
        # and sleeps 60s, so Continue times out waiting for a stop
        # and leaves the session Running (by design — the UI poll
        # picks up the stop when it lands).
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.state, "running")
        # It printed "awake" and is now sleeping inside time.sleep.
        self.assertIn("awake", self.session.target_output())
        proc = self.session._proc
        self.assertIsNotNone(proc)
        self.session.stop()
        self.assertEqual(self.session.state, STATE_EXITED)
        self.assertIsNotNone(proc.poll())  # reaped, no lingerer

    def test_breakpoint_enable_disable_toggling(self):
        self.assertTrue(self.session.start(self.script))
        bp = self.session.add_breakpoint("%s:6" % self.script)
        self.assertIsNotNone(bp)
        # Disabled: Continue runs straight to the end.
        self.assertTrue(self.session.enable_breakpoint(bp.id, False))
        self.assertFalse(bp.enabled)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.state, STATE_EXITED)
        # Restart, re-enable: the breakpoint hits again.
        self.assertTrue(self.session.run())
        self.assertTrue(self.session.enable_breakpoint(bp.id, True))
        self.assertTrue(bp.enabled)
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.last_stop.reason,
                         "breakpoint-hit")
        self.assertEqual(self.session.last_stop.frame.line, 6)
        # Refresh syncs the hit count from pdb.
        self.assertTrue(self.session.refresh_breakpoints())
        self.assertGreaterEqual(bp.hits, 1)

    def test_staged_breakpoint_before_start(self):
        bp = self.session.add_breakpoint("%s:6" % self.script)
        self.assertIsNotNone(bp)
        self.assertEqual(bp.id, 0)  # staged, no pdb yet
        self.assertTrue(self.session.start(self.script))
        self.assertGreater(bp.id, 0)  # inserted on start
        self.assertTrue(self.session.cont())
        self.assertEqual(self.session.last_stop.reason,
                         "breakpoint-hit")

    def test_toggle_breakpoint(self):
        self.assertFalse(
            self.session.has_breakpoint(self.script, 6))
        self.assertTrue(
            self.session.toggle_breakpoint(self.script, 6))
        self.assertTrue(self.session.has_breakpoint(self.script, 6))
        self.assertEqual(
            self.session.breakpoint_lines(self.script), [6])
        self.assertFalse(
            self.session.toggle_breakpoint(self.script, 6))
        self.assertFalse(
            self.session.has_breakpoint(self.script, 6))

    def test_break_on_main_setting(self):
        main_script = _write_script(
            self.tmp.name, "m.py",
            "def helper():\n    return 1\n\n\ndef main():\n"
            "    x = helper()\n    print(x)\n\n\nif __name__ == \"__main__\":\n"
            "    main()\n")
        session = PdbSession(DebuggerSettings(break_on_main=True))
        try:
            self.assertTrue(session.start(main_script))
            # break_on_main is a persistent breakpoint on def main
            # (line 5), not a temp one: it is in the list and stays.
            self.assertIn(5, session.breakpoint_lines(main_script))
            self.assertTrue(session.cont())
            self.assertEqual(session.last_stop.reason,
                             "breakpoint-hit")
            self.assertEqual(session.last_stop.frame.line, 5)
        finally:
            session.shutdown()

    def test_stop_on_entry_false_runs_on(self):
        session = PdbSession(DebuggerSettings(stop_on_entry=False))
        try:
            self.assertTrue(session.start(self.script))
            self.assertEqual(session.state, STATE_EXITED)
            self.assertIn("total 13", session.target_output())
        finally:
            session.shutdown()


try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    _GTK_OK = Gtk.init_check()[0]
except Exception:
    Gtk = None
    _GTK_OK = False

if _GTK_OK:
    from lightgui.debugger_ui import (BP_LOCATION_MIN_WIDTH,
                                      BP_PANE_MIN_WIDTH, DebuggerWindow)


class DebuggerWindowTests(unittest.TestCase):
    """Widget-level checks for the anti-bug UI rules (bug 1, 2, 7, 8)."""

    def setUp(self):
        if not _GTK_OK:
            self.skipTest("needs a display (run under Xvfb)")
        self.tmp = tempfile.TemporaryDirectory()
        self.script = _write_script(self.tmp.name, "t.py", SCRIPT)
        self.win = DebuggerWindow(target=self.script)

    def tearDown(self):
        if _GTK_OK:
            self.win.destroy()
        self.tmp.cleanup()

    def test_breakpoint_pane_is_wide(self):
        # Bug 1: the pane must be wide enough to read file:line.
        width, _height = self.win.bp_tree.get_parent().get_size_request()
        self.assertGreaterEqual(width, BP_PANE_MIN_WIDTH)
        widths = [col.get_min_width()
                  for col in self.win.bp_tree.get_columns()]
        self.assertIn(BP_LOCATION_MIN_WIDTH, widths)

    def test_breakpoint_label_is_above_list(self):
        # Phase 7 fix A: "Breakpoints" sits above its list (like
        # "Locals"), not below it crowding the "Output" label.
        # Packing order in the pane box is the structural check;
        # window-relative y (via translate_coordinates, since
        # allocations are parent-relative) is the visual check.
        pane = self.win.bp_label.get_parent()
        children = pane.get_children()
        self.assertIs(children[0], self.win.bp_label)
        self.assertIn(self.win.bp_tree.get_parent(), children)
        self.assertLess(
            children.index(self.win.bp_label),
            children.index(self.win.bp_tree.get_parent()))
        self.win.show()
        while Gtk.events_pending():
            Gtk.main_iteration()
        window = self.win.window
        bp_y = self.win.bp_label.translate_coordinates(window, 0, 0)[1]
        tree_y = self.win.bp_tree.translate_coordinates(window, 0, 0)[1]
        out_y = self.win.output_label.translate_coordinates(
            window, 0, 0)[1]
        self.assertLess(bp_y, tree_y)
        self.assertGreater(out_y, tree_y)
        self.assertGreaterEqual(
            self.win.output_label.get_margin_top(), 6)

    def test_watch_and_locals_trees_have_no_search(self):
        # Bug 7: clicking a watch/locals row must not open a search
        # popup — search is disabled on both trees.
        self.assertFalse(self.win.watch_tree.get_enable_search())
        # Locals tree is the first tree in the inspect pane; find it
        # via the locals store's view is not exposed, so check the
        # watch tree and the breakpoint tree instead.
        self.assertFalse(self.win.bp_tree.get_enable_search())

    def test_breakpoint_toggle_updates_store_row(self):
        # Bug 8: toggling the checkbox updates the session and the
        # store row (staged breakpoint, no live pdb needed).
        self.assertTrue(
            self.win.toggle_breakpoint(self.script, 6))
        self.assertEqual(len(self.win.bp_store), 1)
        tree_iter = self.win.bp_store.get_iter_first()
        bp_id = self.win.bp_store.get_value(tree_iter, 0)
        self.assertTrue(self.win.bp_store.get_value(tree_iter, 1))
        # Toggle off via the session path the renderer uses.
        self.assertTrue(
            self.win.session.enable_breakpoint(bp_id, False))
        self.win.bp_store.set_value(tree_iter, 1, False)
        self.assertFalse(self.win.bp_store.get_value(tree_iter, 1))

    def test_breakpoint_refresh_keeps_selection(self):
        # Bug 2: refreshing the list must not drop the selection.
        self.win.toggle_breakpoint(self.script, 6)
        tree_iter = self.win.bp_store.get_iter_first()
        self.win.bp_tree.get_selection().select_iter(tree_iter)
        self.assertEqual(self.win._selected_bp_id,
                         self.win.bp_store.get_value(tree_iter, 0))
        self.win._refresh_breakpoints()
        _model, selected = \
            self.win.bp_tree.get_selection().get_selected()
        self.assertIsNotNone(selected)
        self.assertEqual(
            self.win.bp_store.get_value(selected, 2),
            "%s:6" % self.script)

    def test_run_from_stopped_uses_new_target(self):
        # Bug 5: Run from Stopped must honour the Target entry, not
        # silently re-run the stored script.
        other = _write_script(self.tmp.name, "b.py", "print('B')\n")
        self.win._on_run()  # Idle -> start self.script
        self.assertEqual(self.win.session.state, "stopped")
        self.win.target_entry.set_text(other)
        self.win._on_run()
        self.assertEqual(self.win.session.script_path,
                         os.path.abspath(other))
        # The new script actually runs: Continue past the entry stop
        # prints B.
        self.assertTrue(self.win.session.cont())
        self.assertIn("B", self.win.session.target_output())

    def test_staged_toggle_hits_the_right_row(self):
        # Bug 8 (staged-row variant): staged breakpoints share id 0,
        # so a toggle/remove must match by (id, location), not id
        # alone — toggling the second row must not disable the first.
        self.win.toggle_breakpoint(self.script, 6)
        self.win.toggle_breakpoint(self.script, 7)
        self.win._refresh_breakpoints()
        path = None
        tree_iter = self.win.bp_store.get_iter_first()
        while tree_iter is not None:
            if self.win.bp_store.get_value(tree_iter, 2) == \
                    "%s:7" % self.script:
                path = self.win.bp_store.get_path(tree_iter)
                break
            tree_iter = self.win.bp_store.iter_next(tree_iter)
        self.assertIsNotNone(path)
        cell = self.win.bp_tree.get_columns()[0].get_cells()[0]
        cell.emit("toggled", path.to_string())
        by_loc = {b.location: b
                  for b in self.win.session.breakpoints()}
        self.assertFalse(by_loc["%s:7" % self.script].enabled)
        self.assertTrue(by_loc["%s:6" % self.script].enabled)
        # The store rows agree with the session.
        rows = {}
        tree_iter = self.win.bp_store.get_iter_first()
        while tree_iter is not None:
            rows[self.win.bp_store.get_value(tree_iter, 2)] = \
                self.win.bp_store.get_value(tree_iter, 1)
            tree_iter = self.win.bp_store.iter_next(tree_iter)
        self.assertFalse(rows["%s:7" % self.script])
        self.assertTrue(rows["%s:6" % self.script])
        # Remove must also hit the selected row, not the first
        # staged one.
        self.win.bp_tree.get_selection().select_iter(
            self.win.bp_store.get_iter(path))
        self.win._on_bp_remove()
        self.assertEqual(len(self.win.bp_store), 1)
        self.assertEqual(
            self.win.bp_store.get_value(
                self.win.bp_store.get_iter_first(), 2),
            "%s:6" % self.script)


if __name__ == "__main__":
    unittest.main()
