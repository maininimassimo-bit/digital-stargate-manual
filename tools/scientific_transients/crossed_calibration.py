"""Planning sensitivity only. No sample selection, outcome or qualification."""
import math
from fractions import Fraction
from itertools import combinations


def _label(value):
    return (type(value) is str and 0 < len(value) <= 256
            and value.isprintable() and value.strip() == value)


def sensitivity(stars, references, x, y):
    """Hypothetical one-sided 95% upper limit with zero alarms on 59 CCDs.

    Keys are integer CCD numbers. Values are STARFIL families without the
    chip suffix (None for missing) and exact (PHOTREF, PLVER, FILTER) tuples.
    Each missing family is treated as a singleton in this scenario only.
    Independent shocks have survival (1-p)**weight. A control sees its own
    shock of weight 1-x-y plus one shock per group of weights x and y.
    These weights are not correlations. Inputs must be audited upstream.
    """
    for mapping in (stars, references):
        if (type(mapping) is not dict or len(mapping) != 59
                or any(type(c) is not int or not 1 <= c <= 62 for c in mapping)):
            raise ValueError("Expected 59 distinct DECam CCD numbers")
    if stars.keys() != references.keys():
        raise ValueError("Mismatched CCD inventories")
    if any(v is not None and not _label(v) for v in stars.values()):
        raise ValueError("Invalid star flat family")
    if any(type(t) is not tuple or len(t) != 3 or not all(map(_label, t))
           for t in references.values()):
        raise ValueError("Invalid reference tuple")
    if any(type(w) not in (int, float) or not 0 <= w <= 1 for w in (x, y)):
        raise ValueError("Invalid shock weights")
    # Interpret decimal scenarios such as 0.8 + 0.2 exactly.
    x, y = Fraction(str(x)), Fraction(str(y))
    if x + y > 1:
        raise ValueError("Invalid shock weights")
    missing = sum(v is None for v in stars.values())
    ns = len(set(stars.values()) - {None}) + missing
    nr = len(set(references.values()))
    first = second = both = 0
    for a, b in combinations(stars, 2):
        s = stars[a] is not None and stars[a] == stars[b]
        r = references[a] == references[b]
        first += s
        second += r
        both += s and r
    # Count each latent shock once for the all-zero outcome.
    exponent = 59 - (59 - ns) * x - (59 - nr) * y
    return dict(star_groups=ns, reference_groups=nr, missing=missing,
                star_pairs=first, reference_pairs=second, overlap=both,
                union=first + second - both,
                hypothetical_upper95=-math.expm1(math.log(.05) / float(exponent)))


def from_triplets(plan, masks, headers, x, y):
    """Join independently verified Clock C metadata before model evaluation.

    Tuples only. Plan rows: (ccd, (exp1, exp2, exp3)). Mask rows:
    (exp, ccd, STARFIL or None, FILTER). Header rows:
    (exp, PHOTREF, PLVER, FILTER). Exposure IDs are canonical decimal strings.
    """
    def table(rows, count, width):
        if (type(rows) is not tuple or len(rows) != count
                or any(type(r) is not tuple or len(r) != width for r in rows)):
            raise ValueError("Invalid metadata table")
        return rows

    def exposure(i):
        if (type(i) is not str or not i.isascii() or not i.isdecimal()
                or i.startswith("0")):
            raise ValueError("Invalid exposure identity")
        return i

    expected = {}
    seen = set()
    for c, ids in table(plan, 59, 2):
        if (type(c) is not int or not 1 <= c <= 62 or c in seen
                or type(ids) is not tuple or len(ids) != 3):
            raise ValueError("Invalid CCD triplet")
        seen.add(c)
        for i in ids:
            if exposure(i) in expected:
                raise ValueError("Repeated exposure")
            expected[i] = c
    refs = {}
    for i, ref, ver, band in table(headers, 177, 4):
        if (exposure(i) not in expected or i in refs
                or not all(map(_label, (ref, ver, band)))):
            raise ValueError("Invalid exposure header")
        refs[i] = (ref, ver, band)
    stars, joint, used = {}, {}, set()
    for i, c, name, band in table(masks, 177, 4):
        if (exposure(i) not in expected or i in used or type(c) is not int
                or c != expected[i] or not _label(band) or band != refs[i][2]):
            raise ValueError("Mask identity or filter mismatch")
        used.add(i)
        suffix = f"_{c:02d}.fits"
        family = None
        if name is not None:
            if not _label(name) or not name.endswith(suffix):
                raise ValueError("STARFIL suffix mismatch")
            family = name[:-len(suffix)]
        if (stars.setdefault(c, family) != family
                or joint.setdefault(c, refs[i]) != refs[i]):
            raise ValueError("Calibration changed within triplet")
    return sensitivity(stars, joint, x, y)
