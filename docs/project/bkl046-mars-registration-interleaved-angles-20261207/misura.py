"""Stress-test the candidate registration envelope on additional directions and shift magnitudes."""
from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path
import sys
import types

SOURCE = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-fotometria-sensibilita-registrazione-20261204")
PINS = {
    "verifica.py": "d94997615ea698ae989c5fcdac76281543ab778d93a5a79048bbff1427d5f74b",
    "riscontro.json": "105eebd3c10e1d171e7354a89964450a1e77d2fbc959c7adacdcbf56c49f3f06",
}
OLD = (.005, .01, .025, .05, .1)
INTERMEDIATE = (.015, .035, .075)
RADII = ("3", "7")
ANGLES = (0, 180, 90, 270, 45, 315, 135, 225)
EXTRA = tuple(11.25 * i for i in range(32) if i % 4)


def pinned(name):
    raw = (SOURCE / name).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Original source differs: {name}")
    return raw


def p90(row, radius):
    return max(row[kind][radius]["p90AbsolutePp"] for kind in ("errors", "sharedErrors"))


def run():
    previous = json.loads(pinned("riscontro.json"))
    if previous["nativeExecutions"] or previous["scientificClosures"]:
        raise ValueError("Unexpected parent scope")
    bank = types.ModuleType("frozen_photometry_bank")
    bank.__file__ = str(SOURCE / "verifica.py")
    exec(compile(pinned("verifica.py"), bank.__file__, "exec"), bank.__dict__)
    estimator = bank.load()
    meta, original, matches = estimator.preflight()
    inputs = {
        field: (field, meta[field], original["results"][field]["records"], matches[field]["records"], estimator)
        for field in ("Orion", "M20")
    }
    for field, args in inputs.items():
        if bank.evaluate(*args) != previous["results"][field]:
            raise ValueError(f"Original eight-direction replay differs: {field}")

    old_vectors = bank.DIRECTIONS
    bank.DIRECTIONS = (*old_vectors, *((cos(radians(a)), sin(radians(a))) for a in EXTRA))
    bank.STEPS = tuple(sorted((*OLD, *INTERMEDIATE)))
    fields = {}
    for field, args in inputs.items():
        dense = bank.evaluate(*args)
        if set(dense) != {"0.0", *(str(s) for s in bank.STEPS)}:
            raise ValueError(f"Expanded grid differs: {field}")
        historic = previous["results"][field]
        steps = {}
        for step in bank.STEPS:
            matched = next(value for value in OLD if value >= step)
            used = [(1 if s == 0 else 8, historic[str(s)]) for s in (0., *OLD) if s <= matched]
            region = dense[str(step)]
            if len(region["directions"]) != 32:
                raise ValueError(f"Expanded angles missing at {step}")
            rows = dict(zip((*ANGLES, *EXTRA), region["directions"], strict=True))
            aperture = {}
            for radius in RADII:
                threshold = max(p90(r, radius) for count, old in used for r in old["directions"][:count])
                peak = max(rows, key=lambda a: p90(rows[a], radius))
                max_value = p90(rows[peak], radius)
                exceeding = [a for a, row in rows.items() if p90(row, radius) > threshold + 1e-10]
                aperture[radius] = dict(
                    oldEmpiricalEnvelopePp=threshold, measuredPeakPp=max_value, peakAngleDeg=peak,
                    excessPp=max_value - threshold, anglesExceeding=sorted(exceeding),
                    directionP90Pp={str(a): p90(row, radius) for a, row in sorted(rows.items())},
                )
            steps[str(step)] = dict(oldMatchPx=matched, sharedStars=region["starsAcceptedAllDirections"],
                                   acceptedRange=[min(row["accepted"] for row in rows.values()),
                                                  max(row["accepted"] for row in rows.values())],
                                   apertures=aperture)
        fields[field] = steps
    return dict(schema="BKL046_ZTF_REGISTRATION_ENVELOPE_INTERLEAVED_V1", pins=PINS, fields=fields,
                originalEightDirectionReplayExact=True, physicalTargetPairsUnchanged=True,
                simulatedShiftAndGain=True, nativeAcceptanceLimitsApproved=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    raw = (json.dumps(run(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
