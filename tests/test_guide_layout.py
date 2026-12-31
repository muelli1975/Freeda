"""Measure the live Windows track separately from the unmodified package."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from freeda.controls_guide import _guide_scrollbar, ui


class GuideTests(unittest.TestCase):
    def test_drawn_scrollbar(self):
        # Run the same control and bindings on X11 and Aqua. Only the
        # Windows worker captures the native desktop to check its pixels.
        from PIL import ImageGrab
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.geometry('260x260+30+40')
        root.attributes('-topmost', True)
        ui.control_colors(ttk.Style(root))
        calls = []
        bar = _guide_scrollbar(root, lambda *args: calls.append(args))
        bar.set(.2, .5)
        bar.place(x=20, y=15, height=220)
        root.update()
        bar.event_generate('<Motion>', x=3, y=5, warp=True)
        root.update()
        x = bar.winfo_width() // 2
        left, top = bar.winfo_rootx(), bar.winfo_rooty()
        root.after(200)
        root.update()
        rows = {}
        for y in range(bar.winfo_height()):
            rows.setdefault(bar.identify(x, y).split('.')[-1], []).append(y)
        thumb = rows['thumb'][len(rows['thumb']) // 2]
        if sys.platform == 'win32':
            region = ImageGrab.grab((left, top, left + bar.winfo_width(), top + bar.winfo_height()))
            track = [region.getpixel((x, y))[:3] for y in rows['trough']]
            self.assertGreater(track.count((24, 24, 24)), .8 * len(track))
            self.assertIn(region.getpixel((x, thumb))[:3], [(85,)*3, (115,)*3])
        if 'uparrow' not in rows and root.tk.call('tk', 'windowingsystem') == 'aqua':
            self.assertTrue(rows['trough'])
            return
        for name in ('uparrow', 'downarrow'):
            y = rows[name][len(rows[name]) // 2]
            bar.event_generate('<ButtonPress-1>', x=x, y=y)
            bar.event_generate('<ButtonRelease-1>', x=x, y=y)
        self.assertEqual(calls, [('scroll', '-1', 'units'), ('scroll', '1', 'units')])
        bar.event_generate('<ButtonPress-1>', x=x, y=thumb)
        bar.event_generate('<B1-Motion>', x=x, y=thumb + 20)
        bar.event_generate('<ButtonRelease-1>', x=x, y=thumb + 20)
        self.assertTrue(any(c[0] == 'moveto' and float(c[1]) > .2 for c in calls))


if __name__ == '__main__':
    unittest.main()
