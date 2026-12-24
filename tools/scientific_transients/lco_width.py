"""Width conversion limited to the inspected LCO BANZAI SCI card conventions."""
import math


def fwhm_pixels(*, version, fwhm, fwhm_comment, scale, scale_comment):
    """Return nominal full width in pixels, never Gaussian sigma."""
    if type(version) is not str or version not in ("1.10.0", "1.11.0"):
        raise ValueError("PIPEVER")
    for value, comment, unit, field in (
        (fwhm, fwhm_comment, "[arcsec]", "L1FWHM"),
        (scale, scale_comment, "[arcsec/pixel]", "PIXSCALE"),
    ):
        if (type(value) not in (int, float) or not 0 < value <= 1e100
                or type(comment) is not str or comment.split(maxsplit=1)[:1] != [unit]):
            raise ValueError(field)
    width = fwhm / scale
    if not math.isfinite(width) or width <= 0:
        raise ValueError("WIDTH")
    return width
