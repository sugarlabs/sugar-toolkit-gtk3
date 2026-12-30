# Copyright (C) 2026
#
# This library is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License as published by the Free Software Foundation; either
# version 2 of the License, or (at your option) any later version.
#
# Regression tests for sugar-toolkit-gtk3 issue #372:
# palette positioned away from its parent button after a screen resize.

import unittest
from unittest.mock import patch

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("SugarGestures", "1.0")

from gi.repository import Gdk
from gi.repository import Gtk

import sugar3
from sugar3.graphics import palettewindow
from sugar3.graphics.palettewindow import Invoker


class _RectInvoker(Invoker):
    """Invoker whose anchor rectangle is set directly by the test."""

    def __init__(self, x, y, width=40, height=40):
        Invoker.__init__(self)
        # Skip the pointer lookup, which needs a realized parent widget.
        self._cursor_x = self._cursor_y = 0
        self.rectangle = Gdk.Rectangle()
        self.rectangle.x = x
        self.rectangle.y = y
        self.rectangle.width = width
        self.rectangle.height = height

    def get_rect(self):
        return self.rectangle


def _dim(width, height):
    req = Gtk.Requisition()
    req.width = width
    req.height = height
    return req


class TestPaletteScreenResize(unittest.TestCase):

    def setUp(self):
        self._w = patch.object(Gdk.Screen, "width", return_value=1024)
        self._h = patch.object(Gdk.Screen, "height", return_value=768)
        self.screen_width = self._w.start()
        self.screen_height = self._h.start()
        self.addCleanup(self._w.stop)
        self.addCleanup(self._h.stop)

    def _resize(self, width, height):
        self.screen_width.return_value = width
        self.screen_height.return_value = height

    def test_imports_repo_module(self):
        # Documents which palettewindow module the run exercised.
        print("sugar3.__file__ =", sugar3.__file__)
        print("palettewindow.__file__ =", palettewindow.__file__)
        self.assertTrue(palettewindow.__file__.endswith("palettewindow.py"))

    def test_baseline_1024x768_stop_button_palette_below(self):
        # Stop button near the top-right corner of a 1024x768 screen.
        inv = _RectInvoker(975, 0, 45, 55)
        pos = inv.get_position(_dim(160, 40))
        self.assertEqual(pos.y, 55)
        self.assertGreaterEqual(pos.x, 0)
        self.assertLessEqual(pos.x + pos.width, 1024)
        # Palette is horizontally adjacent to / under the button, not at x=0.
        self.assertGreater(pos.x, 700)

    def test_position_after_expand_1024x768_to_1280x720(self):
        # Button moves to the right edge of the wider screen (x ~ 1230),
        # which is outside the original 1024-wide screen.
        inv = _RectInvoker(1230, 0, 45, 55)
        self._resize(1280, 720)
        pos = inv.get_position(_dim(160, 40))
        self.assertEqual(pos.y, 55)
        self.assertLessEqual(pos.x + pos.width, 1280)
        self.assertGreaterEqual(pos.x + pos.width, 1230)
        self.assertGreater(pos.x, 1000)
        self.assertEqual(inv._screen_area.width, 1280)
        self.assertEqual(inv._screen_area.height, 720)

    def test_alignment_after_expand(self):
        inv = _RectInvoker(1100, 40)
        self._resize(1280, 720)
        pos = inv.get_position_for_alignment(inv.BOTTOM[0], _dim(180, 80))
        self.assertIsNotNone(pos)
        self.assertEqual((pos.x, pos.y), (1100, 80))

    def test_get_alignment_after_expand(self):
        inv = _RectInvoker(1100, 40)
        self._resize(1280, 720)
        alignment = inv.get_alignment(_dim(180, 80))
        self.assertIn(alignment, inv.BOTTOM)

    def test_position_after_shrink(self):
        inv = _RectInvoker(975, 0, 45, 55)
        # Baseline fits in 1024.
        inv.get_position(_dim(160, 40))
        self._resize(800, 600)
        inv.rectangle.x = 750
        pos = inv.get_position(_dim(160, 40))
        self.assertLessEqual(pos.x + pos.width, 800)
        self.assertGreaterEqual(pos.x, 0)
        self.assertEqual(inv._screen_area.width, 800)

    def test_height_shrink_keeps_palette_on_screen(self):
        inv = _RectInvoker(100, 700, 40, 40)
        self._resize(1024, 720)
        pos = inv.get_position(_dim(160, 200))
        self.assertLessEqual(pos.y + pos.height, 720)
        self.assertGreaterEqual(pos.y, 0)


if __name__ == "__main__":
    unittest.main()
