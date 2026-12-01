"""Tests for lightgui.xframe.palette: 547 widgets, 11 sections, 36 legacy."""

import unittest

from lightgui.xframe import palette

EXPECTED_SECTIONS = {
    "Windows & Dialogs": 28,
    "Containers & Layout": 34,
    "Buttons": 24,
    "Display": 33,
    "Text & Entry": 28,
    "Choosers": 10,
    "Views & Lists": 17,
    "Menus & Toolbars": 16,
    "Misc / X": 4,
    "Stock Market": 287,
    "Instrumentation": 66,
}


class PaletteTests(unittest.TestCase):
    def test_547_entries(self):
        self.assertEqual(len(palette.PALETTE), 547)

    def test_11_sections_in_c_palette_order(self):
        self.assertEqual(list(palette.SECTIONS),
                         list(EXPECTED_SECTIONS))
        self.assertEqual(len(palette.SECTIONS), 11)

    def test_section_counts_match_c_palette_header(self):
        for section, count in EXPECTED_SECTIONS.items():
            self.assertEqual(len(palette.by_section(section)), count,
                             section)

    def test_indices_are_0_to_546(self):
        self.assertEqual(sorted(e.index for e in palette.PALETTE),
                         list(range(547)))

    def test_names_unique(self):
        names = [e.name for e in palette.PALETTE]
        self.assertEqual(len(set(names)), 547)

    def test_default_sizes_positive(self):
        for entry in palette.PALETTE:
            self.assertGreater(entry.default_w, 0, entry.name)
            self.assertGreater(entry.default_h, 0, entry.name)

    def test_find_and_by_index(self):
        entry = palette.find("GtkButton")
        self.assertEqual(entry.index, 10)
        self.assertEqual(entry.section, "Buttons")
        self.assertEqual(entry.archetype, "Button")
        self.assertEqual(palette.by_index(10), entry)
        self.assertIsNone(palette.find("GtkNoSuchWidget"))
        self.assertIsNone(palette.by_index(999))

    def test_archetypes_are_known(self):
        from lightgui.xframe import core
        for entry in palette.PALETTE:
            self.assertIn(entry.archetype, core.ARCHETYPE_CLASSES,
                          entry.name)

    def test_legacy_types_36_and_not_placeable(self):
        self.assertEqual(len(palette.LEGACY_TYPES), 36)
        self.assertEqual(palette.LEGACY_TYPES[0][0], "Button")
        self.assertEqual(palette.LEGACY_TYPES[-1][0], "Plot")
        for key, _pal_id, _w, _h in palette.LEGACY_TYPES:
            self.assertIsNone(palette.find(key),
                              "legacy key must not be a registry kind")

    def test_total_entries_583(self):
        self.assertEqual(len(palette.PALETTE) + len(palette.LEGACY_TYPES),
                         583)


if __name__ == "__main__":
    unittest.main()
