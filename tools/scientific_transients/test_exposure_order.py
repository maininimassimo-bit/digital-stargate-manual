from dataclasses import replace
import unittest

from tools.scientific_transients.exposure_bounds import Exposure
from tools.scientific_transients.exposure_order import pilot_order


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.rows = [Exposure(f"{i:064x}", i*10, 0, 5, 0,
                              (i*10, i*10), (i*10+5, i*10+5))
                     for i in range(208)]
        self.keys = [r.frame_sha256 for r in self.rows]
        self.sessions = self.keys[:104], self.keys[104:]

    def test_reverse_transport_and_clock_reset(self):
        rows = [replace(r, stamp=r.stamp + (i >= 104)*2)
                for i, r in enumerate(self.rows)]
        a, b = pilot_order(self.sessions, rows[::-1], (0, 2), 0)
        self.assertEqual(a+b, tuple(rows))
        with self.assertRaisesRegex(ValueError, "CLOCK"):
            pilot_order(self.sessions, rows, (0, 1), 0)

    def test_swaps(self):
        for i in range(207):
            k = self.keys.copy()
            k[i], k[i+1] = k[i+1], k[i]
            with self.assertRaisesRegex(ValueError, "ORDER"):
                pilot_order((k[:104], k[104:]), self.rows, (0, 0), 0)
        with self.assertRaisesRegex(ValueError, "ORDER"):
            pilot_order(self.sessions[::-1], self.rows, (0, 0), 0)

    def test_touching_uncertainty_at_boundary(self):
        self.rows[103] = replace(self.rows[103], closed=(1035, 1040))
        with self.assertRaisesRegex(ValueError, "ORDER"):
            pilot_order(self.sessions, self.rows, (0, 0), 0)

    def test_identity_and_coverage(self):
        for rows in (self.rows[:-1], self.rows[1:]+self.rows[1:2],
                     self.rows[1:]+[replace(self.rows[0], frame_sha256="f"*64)],
                     self.rows[1:]+[None]):
            with self.assertRaises(ValueError):
                pilot_order(self.sessions, rows, (0, 0), 0)
        for sessions in ((self.keys[:103], self.keys[103:]), self.sessions[:1],
                         self.sessions*2, (self.keys[:104], self.keys[:104])):
            with self.assertRaises(ValueError):
                pilot_order(sessions, self.rows, (0, 0), 0)

    def test_malformed_matched_digest(self):
        self.sessions[1][-1] = "Z"*64
        self.rows[-1] = replace(self.rows[-1], frame_sha256="Z"*64)
        with self.assertRaisesRegex(ValueError, "FRAME"):
            pilot_order(self.sessions, self.rows, (0, 0), 0)
