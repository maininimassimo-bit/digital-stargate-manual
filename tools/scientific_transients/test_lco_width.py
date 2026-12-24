import math
import unittest

from tools.scientific_transients.lco_width import fwhm_pixels


class WidthTests(unittest.TestCase):
    def measure(self, **args):
        defaults = dict(version="1.11.0", fwhm=1.880352016441864,
                        fwhm_comment="[arcsec] Frame FWHM in arcsec",
                        scale=0.389, scale_comment="[arcsec/pixel] Nominal pixel scale on sky")
        return fwhm_pixels(**{**defaults, **args})

    def test_science_frames(self):
        self.assertAlmostEqual(self.measure(), 4.833809810904534)
        self.assertAlmostEqual(self.measure(version="1.10.0", fwhm=2.618448680407812,
                                            scale=.58), 4.514566690358297)

    def test_fwhm_not_sigma(self):
        self.assertEqual(self.measure(fwhm=3, scale=.5), 6)

    def test_require_card_units(self):
        for key in ("scale_comment", "fwhm_comment"):
            for bad in (None, "", "[pix]", "unknown [arcsec]", "[arcsec/pixel]x", 5):
                with self.assertRaises(ValueError):
                    self.measure(**{key: bad})
        with self.assertRaises(ValueError):
            self.measure(fwhm_comment="[arcsec/pixel]", scale_comment="[arcsec]")

    def test_require_scope(self):
        for version in (None, "1.11", "1.11.1", "unknown"):
            with self.assertRaisesRegex(ValueError, "PIPEVER"):
                self.measure(version=version)

    def test_bad_values(self):
        for key in ("scale", "fwhm"):
            for bad in (None, True, 0, -1, "1.2", math.nan, math.inf, 10**400):
                with self.assertRaises(ValueError):
                    self.measure(**{key: bad})
        with self.assertRaisesRegex(ValueError, "WIDTH"):
            self.measure(scale=5e-324)
        with self.assertRaisesRegex(ValueError, "WIDTH"):
            self.measure(fwhm=5e-324, scale=10)
