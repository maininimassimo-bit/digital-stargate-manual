import unittest

from tools.scientific_transients.forced_profile import profile_quartet

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "NumPy required")
class TestProfile(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[-14:15, -14:15]
        signal = 100 * np.exp(-((y-1)**2 + (x+2)**2) / 4.5)
        self.z = np.random.default_rng(42).normal(size=(4, 2, 29, 29))
        self.z[:, 0] += signal
        self.mask = np.zeros_like(self.z, dtype=bool)

    def test_offsets_and_independent_sites(self):
        s, o, t = profile_quartet(self.z, self.mask)
        self.assertEqual(s.shape, (5, 2))
        np.testing.assert_array_equal(o[:, 0], [[1, -2]] * 5)
        self.assertFalse(t.any())
        a, b, _ = profile_quartet(5*self.z[:, :1]+12, self.mask[:, :1])
        np.testing.assert_allclose(s[:, :1], a)
        np.testing.assert_array_equal(o[:, :1], b)
        avg = np.repeat(self.z.mean(0, keepdims=True), 4, axis=0)
        np.testing.assert_allclose(profile_quartet(avg, self.mask)[0][0], s[4])

    def test_reject(self):
        for z, m in [(self.z[:3], self.mask[:3]), (self.z, self.mask[:, :1]),
                     (self.z, self.mask.astype(int)), (self.z, ~self.mask),
                     (self.z*0, self.mask), (self.z*np.nan, self.mask)]:
            with self.assertRaises(ValueError):
                profile_quartet(z, m)

    def test_tied_peaks(self):
        repeated = np.repeat(self.z[..., :1, :], 29, axis=-2)
        _, offsets, tied = profile_quartet(repeated, self.mask)
        self.assertTrue(tied.all())
        self.assertTrue((offsets[..., 0] == -3).all())
