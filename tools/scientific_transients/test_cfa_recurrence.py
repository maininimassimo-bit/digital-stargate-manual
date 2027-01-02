import unittest

from .cfa_recurrence import measure

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy')
class RecurrenceTests(unittest.TestCase):
    def setUp(self):
        self.mask = np.zeros((9, 141), bool)
        self.mask[4, 70] = True

    def frame(self, i):
        a = np.full(self.mask.shape, 65000, dtype=np.uint16)
        a[0, 0] = i
        a[4, 70] += int(i != 1)
        a[4, 6] = 65535
        a[4, 134] = 0
        a[3::2, :] = 65535
        return str(i), a

    def test_strict_positive_and_inclusive_threshold(self):
        result = measure(self.mask, map(self.frame, range(10)), [self.frame(10)])
        self.assertEqual(result.exposures, (10, 1))
        self.assertEqual(result.positives[:, :, 0].tolist(), [[9, 10, 0], [1, 1, 0]])
        self.assertEqual(result.persistent[:, 0].tolist(), [True, True, False])
        result = measure(self.mask, [self.frame(0)], map(self.frame, range(1, 10)))
        self.assertFalse(result.persistent[0, 0])

    def test_geometry_and_overlap(self):
        for x in (65, 66, 74, 75):
            self.mask[2, x] = True
        self.mask[4, 6] = True
        self.mask[7, 70] = True
        result = measure(self.mask, [self.frame(0)], [self.frame(1)])
        self.assertEqual(result.x.tolist(), [66, 74])
        self.assertEqual(result.y.tolist(), [2, 2])

    def test_reject_invalid(self):
        a = self.frame(1)[1]
        for other in ([], [('1', self.frame(2)[1])], [('2', a.astype('>u2'))],
                      [('2', a.T)], [('2', a.astype(float))], [(' ', a)]):
            with self.assertRaises(ValueError):
                measure(self.mask, [self.frame(1)], other)
        for mask in (self.mask.astype(int), ~self.mask, self.mask[0], np.zeros_like(self.mask)):
            with self.assertRaises(ValueError):
                measure(mask, [self.frame(1)], [self.frame(2)])
