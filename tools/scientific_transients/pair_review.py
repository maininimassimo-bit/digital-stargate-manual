"""Diagnostic review of two already associated detections on original SCI pixels."""

from typing import NamedTuple

from .peak_concentration import peak_fraction


class PairReview(NamedTuple):
    frames: tuple
    fractions: tuple
    flagged_frames: tuple
    missing_frames: tuple
    status: str


def review_pair(first, second):
    """Measure two (frame ID, stamp, valid mask, saturation) records.

    Frame IDs are distinct positive integer archive IDs. The caller must
    establish sky association and project each detection onto its own SCI
    plane. A missing stamp is represented by three None fields. No outcome
    certifies an astronomical detection or rejects a candidate.
    """
    for record in (first, second):
        if type(record) not in (tuple, list) or len(record) != 4:
            raise ValueError("FRAME_RECORD")
        if type(record[0]) is not int or record[0] <= 0:
            raise ValueError("FRAME_ID")
    frames = first[0], second[0]
    if frames[0] == frames[1]:
        raise ValueError("REPEATED_FRAME")

    fractions = []
    flagged = []
    missing = []
    for frame, stamp, valid, saturation in (first, second):
        if stamp is None and valid is None and saturation is None:
            value = None
        else:
            value = peak_fraction(stamp, valid, saturation)
        fractions.append(value)
        if value is None:
            missing.append(frame)
        elif value >= 0.30:
            flagged.append(frame)

    status = "UNRESOLVED" if missing else "REVIEW" if flagged else "NO_SHAPE_FLAG"
    return PairReview(frames, tuple(fractions), tuple(flagged), tuple(missing), status)
