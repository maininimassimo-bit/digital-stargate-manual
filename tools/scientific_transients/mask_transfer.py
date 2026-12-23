"""Offline S1 diagnostics for byte-valued detector flags on identical grids."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Visit:
    # Each tuple contains three entries in exposure order.
    geometry: tuple  # instrument, binning, detector, data, trim, height, width
    reference: str
    frame_ids: tuple
    image_sha256: tuple
    masks: tuple  # row-major uint8 planes as immutable bytes


def _label(value):
    return (type(value) is str and value and value.isprintable()
            and value == value.strip()
            and value.upper() not in ("UNKNOWN", "NONE", "NULL", "N/A"))


def _validate(visit, ids, hashes):
    if type(visit) is not Visit:
        raise ValueError("VISIT")
    grid = visit.geometry
    if (type(grid) is not tuple or len(grid) != 7
            or not all(_label(x) for x in grid[:5])
            or not all(type(x) is int and x > 0 for x in grid[5:])
            or not _label(visit.reference)):
        raise ValueError("GRID")
    for group in (visit.frame_ids, visit.image_sha256, visit.masks):
        if type(group) is not tuple or len(group) != 3:
            raise ValueError("TRIPLE")
    for i, digest, plane in zip(visit.frame_ids, visit.image_sha256, visit.masks):
        if (type(i) is not int or i <= 0 or type(digest) is not str
                or not re.fullmatch("[0-9a-f]{64}", digest)):
            raise ValueError("IDENTITY")
        if i in ids or digest in hashes:
            raise ValueError("REUSE")
        if type(plane) is not bytes or len(plane) != grid[5]*grid[6]:
            raise ValueError("PLANE")
        ids.add(i)
        hashes.add(digest)


def predict_masks(held, training, *, ignore_transient_bits):
    """Return additional (intersection, union) planes, one byte 0/1 per pixel.

    No held pixels enter the prediction. Caller verifies provenance and
    preserves the original flags. No inference about statistical independence.
    """
    if type(training) is not tuple or not training:
        raise ValueError("NO_TRAINING")
    if type(ignore_transient_bits) is not bool:
        raise ValueError("FILTER")
    ids, hashes = set(), set()
    for visit in (held, *training):
        _validate(visit, ids, hashes)
        if visit.geometry != held.geometry or visit.reference != held.reference:
            raise ValueError("MISMATCH")

    keep = 245 if ignore_transient_bits else 255
    table = bytes(int(bool(value & keep)) for value in range(256))
    size = len(held.masks[0])
    common, either = None, 0
    for visit in training:
        a, b, c = (int.from_bytes(p.translate(table), "little") for p in visit.masks)
        persistent = a & b & c
        common = persistent if common is None else common & persistent
        either |= persistent
    return common.to_bytes(size, "little"), either.to_bytes(size, "little")
