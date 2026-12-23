"""Local Gaia DR3 propagation and conditional coverage for R08 diagnostics."""

from math import atan2, cos, degrees, dist, hypot, radians, sin

from .gaia_pairs import pair_catalogs
from .gaia_translation import _point, estimate


def _number(x, lo, hi):
    if type(x) not in (int, float) or not lo <= x <= hi:
        raise ValueError("RANGE")
    return x


def propagate(ra, dec, pmra, pmdec, epoch, *, ref_epoch=2016.0):
    """ICRS degrees, Gaia mas/yr (pmra includes cos dec), Julian years.

    Uniform Cartesian motion with zero radial component at ref_epoch.
    No observer parallax or aberration. The result is a barycentric direction.
    """
    _number(ref_epoch, 2016, 2016)
    if _number(ra, 0, 360) == 360:
        raise ValueError("REFERENCE")
    a, d = radians(ra), radians(_number(dec, -90, 90))
    scale = radians((_number(epoch, 1900, 2100) - ref_epoch) / 3600000)
    east = scale * _number(pmra, -100000, 100000)
    north = scale * _number(pmdec, -100000, 100000)
    equator = cos(d) - north*sin(d)
    z = sin(d) + north*cos(d)
    angle = a + atan2(east, equator)
    longitude = degrees(angle) % 360.0
    return (0.0 if longitude == 360 else longitude,
            degrees(atan2(z, hypot(equator, east))))


def covered_pairs(detections, references, *, image_disk, reference_disk):
    """Retain pairs only where both neighbor searches have full support.

    Each disk is ((x, y), radius) in the same local arcsecond coordinates.
    Supply conservative complete disks at observation epoch, including
    losses from masks and motion. Never prune catalogs before pairing.
    """
    def disk(value):
        if type(value) is not tuple or len(value) != 2:
            raise ValueError("DISK")
        return _point(value[0]), _number(value[1], 0, 3600)

    image, ir = disk(image_disk)
    catalog, cr = disk(reference_disk)
    return tuple(row for row in pair_catalogs(detections, references)
                 if dist(row[2], catalog) + 8 < cr
                 and dist(row[3], image) + 8 < ir)


def estimate_covered(detections, references, targets, *, image_disk,
                     reference_disk, fold=0):
    """Estimate translation after checking coverage of both search disks."""
    pairs = covered_pairs(detections, references, image_disk=image_disk,
                          reference_disk=reference_disk)
    return estimate(pairs, targets, fold)
