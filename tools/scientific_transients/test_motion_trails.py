import unittest

from .motion_trails import detect, _measure

try:
    import numpy as np
    import scipy.ndimage
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires offline NumPy and SciPy')
class TrailTests(unittest.TestCase):
    def setUp(self):
        self.image = np.random.default_rng(782).normal(size=(160, 192)).astype('f4')
        self.mask = np.zeros_like(self.image, dtype=bool)

    def test_horizontal_and_vertical(self):
        self.image[59:62, 46:75] += 18
        self.image[86:115, 129:132] += 18
        self.image[59:62, 59:62] += 5
        self.image[99:102, 129:132] += 5
        original = self.image.copy()
        catalog = detect(self.image, self.mask)
        for x, y, orientation in ((60, 60, 2), (130, 100, 3)):
            matches = [t for t in catalog if abs(t.x-x) <= 4 and abs(t.y-y) <= 4]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0].status, 'PASS')
            self.assertGreater(abs(matches[0][orientation]), .95)
        np.testing.assert_array_equal(original, self.image)
        self.assertFalse(self.mask.any())

    def test_point_source(self):
        y, x = np.indices(self.image.shape)
        self.image += 400 * np.exp(-((x-90)**2 + (y-70)**2) / 6.48)
        peak, = [t for t in detect(self.image, self.mask)
                 if abs(t.x-90) <= 4 and abs(t.y-70) <= 4]
        self.assertEqual(peak.status, 'WEAK_SIDE')

    def test_equal_threshold_one_side_and_mask(self):
        self.image.fill(0)
        self.image[58:63, 58:63] = 4
        self.image[58:63, 49:55] = 2
        self.image[58:63, 66:72] = 1

        def measure():
            return _measure(self.image, self.mask, 60, 60, 1., 0.)

        self.assertEqual(measure()[4:], ('WEAK_SIDE', 1., 1.))
        self.image[58:63, 66:72] = 2
        self.assertEqual(measure().status, 'PASS')
        self.mask[60, 70] = True
        self.assertEqual(measure()[4:], ('MASKED', None, None))

    def test_invalid_signal(self):
        self.image[60, 60] = np.nan
        with self.assertRaisesRegex(ValueError, 'NONFINITE_SIGNAL'):
            detect(self.image, self.mask)
        self.mask[60, 60] = True
        self.assertFalse(any(abs(t.x-60) <= 12 and abs(t.y-60) <= 12
                             for t in detect(self.image, self.mask)))

    def test_invalid_planes(self):
        for image, mask in [(self.image.astype(float), self.mask),
                            (self.image, self.mask.astype(int)),
                            (self.image, self.mask[:-1]),
                            (self.image[:48], self.mask[:48]),
                            (self.image, ~self.mask), (self.image*0, self.mask)]:
            with self.assertRaises(ValueError):
                detect(image, mask)
