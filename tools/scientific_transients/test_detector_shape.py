import math
import unittest

from .detector_shape import shape_contrast


def cutout(f):
    return [[f(x, y) for x in range(-4, 5)] for y in range(-4, 5)]


def compare(image, dx=0., dy=0., sigma=1.):
    return shape_contrast(image, dx=dx, dy=dy, sigma=sigma)


class DetectorShapeTests(unittest.TestCase):
    def test_plane_and_impulses(self):
        def plane(x, y):
            return 500 + 3*x - 4*y

        self.assertEqual(compare(cutout(plane)), (0., 0.))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                image = cutout(lambda x, y: plane(x, y) + 10*(x == i and y == j))
                s, p = compare(image)
                self.assertGreater(p, s)
                self.assertAlmostEqual(p, 10*math.sqrt(1-1/81-(i*i+j*j)/540))

    def test_star_transpose_and_scale(self):
        image = cutout(lambda x, y: math.exp(-((x-1.1)**2 + (y+.3)**2)/2))
        s, p = compare(image, .35, -.3)
        self.assertGreater(s, p)
        other = compare([tuple(3*v for v in row) for row in zip(*image)], -.3, .35)
        self.assertAlmostEqual(other.stellar, 3*s)
        self.assertAlmostEqual(other.impulse, 3*p)

    def test_bad_inputs(self):
        image = cutout(lambda x, y: 1)
        for bad in (None, image[:-1], image + [[]], image[:-1] + [[0]*8]):
            with self.assertRaises(ValueError):
                compare(bad)
        for value in (True, None, '1', math.inf, math.nan, 10**400):
            with self.assertRaises(ValueError):
                compare(cutout(lambda x, y: value if x == y == 4 else 0))
        for kwargs in (dict(dx=.51), dict(dy=-.51), dict(sigma=0),
                       dict(sigma=5), dict(sigma=True), dict(dx=math.nan)):
            with self.assertRaises(ValueError):
                compare(image, **kwargs)
