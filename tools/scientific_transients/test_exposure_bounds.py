from dataclasses import replace
from itertools import product
from random import Random
import unittest

from tools.scientific_transients.exposure_bounds import Exposure, offset_ranges


def frame(i, delta=0):
    t = 100 * i
    return Exposure(f"{i:064x}", t + delta, 0, 10, 0, (t, t), (t + 10, t + 10))


class ExposureTests(unittest.TestCase):
    def test_sign_and_resolution(self):
        for tick in range(-9, 10):
            r = replace(frame(0, tick), stamp_error=1)
            self.assertEqual(offset_ranges([r], (-10, 10), 0), ((tick-1, tick+1),))

    def test_end_constrains_open(self):
        r = replace(frame(0), opened=(-5, 5), closed=(12, 14), duration_error=1)
        self.assertEqual(offset_ranges([r], (-9, 9), 0), ((-5, -1),))
        self.assertIsNone(offset_ranges([replace(r, closed=(17, 18))], (-9, 9), 0))

    def test_both_directions(self):
        rows = [replace(frame(i), stamp_error=10) for i in range(3)] + [frame(3, 5)]
        self.assertEqual(offset_ranges(rows, (-5, 5), 1), ((2, 5), (3, 5), (4, 5), (5, 5)))
        rows[0] = frame(0, 1)
        self.assertIsNone(offset_ranges(rows, (-5, 5), 1))
        self.assertEqual(offset_ranges(rows, (-5, 5), 2), ((1, 1), (1, 3), (3, 5), (5, 5)))

    def test_validate_even_after_contradiction(self):
        r = frame(1)
        for changes in (dict(stamp=True), dict(stamp_error=-1), dict(duration=0),
                        dict(duration_error=10), dict(duration_error=-1), dict(stamp=2**63),
                        dict(opened=(101, 100)), dict(closed=(109, 108)), dict(closed=(1,)),
                        dict(opened=[100, 100]), dict(frame_sha256="X"*64),
                        dict(frame_sha256="a"*63), dict(frame_sha256=frame(0).frame_sha256)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                offset_ranges([frame(0, 100), replace(r, **changes)], (-1, 1), 0)

    def test_inputs(self):
        for rows, bounds, step in (([], (0, 0), 0), ([None], (0, 0), 0),
                                   ([frame(1), frame(0)], (-1, 1), 0),
                                   ([frame(0)], (1, 0), 0), ([frame(0)], (0, 0), -1),
                                   ([frame(0)], (0, 0), False), ([frame(0)], (0, 0.), 1)):
            with self.assertRaises(ValueError):
                offset_ranges(rows, bounds, step)

    def test_enumerated_oracle(self):
        rng = Random(501)
        for _ in range(500):
            rows = []
            allowed = []
            step = rng.randrange(4)
            for i in range(3):
                t = 100*i
                r = replace(frame(i, rng.randint(-4, 4)), stamp_error=rng.randrange(3),
                            duration_error=rng.randrange(3), opened=(t-1, t+2),
                            closed=(t+rng.randint(7, 12), t+13))
                rows.append(r)
                allowed.append([o for o in range(-3, 4) if any(
                    abs(a + o - r.stamp) <= r.stamp_error
                    and abs(b - a - r.duration) <= r.duration_error
                    for a in range(r.opened[0], r.opened[1]+1)
                    for b in range(r.closed[0], r.closed[1]+1))])
            paths = [p for p in product(*allowed) if all(
                abs(a-b) <= step for a, b in zip(p, p[1:]))]
            got = offset_ranges(rows, (-3, 3), step)
            if not paths:
                self.assertIsNone(got)
            else:
                self.assertEqual(len(got), 3)
                for observed, (lo, hi) in zip(zip(*paths), got):
                    self.assertEqual(set(observed), set(range(lo, hi+1)))
