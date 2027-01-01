import unittest

from tools.scientific_transients.raw_strips import inspect_strips

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires numpy')
class StripTests(unittest.TestCase):
    def setUp(self):
        self.raw = np.random.default_rng(990).integers(39000, 39100, (97, 97)).astype('>u2')
        self.dq = np.zeros_like(self.raw)

    def test_axes_and_codes(self):
        self.raw[48, 40:52] = 60000
        self.raw[47, 40:52] = self.raw[49, 40:52] = 39000
        self.dq[49, 43] = 5
        a, b = inspect_strips(self.raw, self.dq)
        self.assertEqual(a.axis, 'x')
        self.assertEqual(a.central_contrast, 21000)
        self.assertEqual(a.runs[-1], (5, -8, 3, (0, 5)))
        self.assertEqual(b.runs[-1], (5, None, None, ()))
        self.assertEqual(inspect_strips(self.raw.T, self.dq.T)[1].runs, a.runs)

    def test_edges(self):
        self.raw[:, 48] = 60000
        self.assertEqual(inspect_strips(self.raw, self.dq)[1].runs[-1],
                         (5, -48, 48, (0,)))

    def test_adu_limit(self):
        image = self.raw.astype('float64')
        image[0, 0] = 2**32 - 1
        self.assertEqual(len(inspect_strips(image, self.dq)), 2)
        with self.assertRaises(ValueError):
            inspect_strips(image.astype('float32'), self.dq)

    def test_refusal(self):
        for a,b in [(self.raw[:-1], self.dq), (self.raw, self.dq.astype(float)),
                    (self.raw, self.dq.astype(int)-1), (self.raw, self.dq+1),
                    (self.raw*0, self.dq), (np.ma.array(self.raw), self.dq),
                    (self.raw*np.nan, self.dq), (self.raw.astype(float)-50000, self.dq)]:
            with self.assertRaises(ValueError):
                inspect_strips(a,b)
