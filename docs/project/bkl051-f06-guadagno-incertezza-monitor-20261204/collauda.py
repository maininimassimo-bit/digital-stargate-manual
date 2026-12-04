"""Exercise the rational bounds and the F06 uncertainty integration."""
from contextlib import contextmanager
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import runpy
import sys

from guadagno import bounds, gain_at, pair, pair_moments

ROOT = Path(__file__).resolve().parent
MONITOR = ROOT.parent/"BKL051-F06-illuminazione-inviluppo-20261204"/"inviluppo.py"
assert sha256(MONITOR.read_bytes()).hexdigest() == "b96aeae7a28ffeb3d36b1a1adacd23ea094d8f419b15de9a47d22b5c5325a8b4"
MON = runpy.run_path(str(MONITOR))


@contextmanager
def refused(code):
    try:
        yield
    except ValueError as exc:
        assert str(exc) == code, str(exc)
    else:
        raise AssertionError(code)


def check_bounds():
    rng = Random(765)
    for _ in range(120):
        stats = tuple(Fraction(rng.randrange(*pair)) for pair in [(1, 200), (1, 200),
                      (-100, 100), (-100, 100), (-100, 100)])
        a = Fraction(rng.randrange(1, 200), 100)
        b = a + Fraction(rng.randrange(0, 100), 200)
        low, high = bounds(stats, a, b)
        tighter = bounds(stats, a, b, pieces=64)
        assert low <= tighter[0] <= tighter[1] <= high
        for i in range(201):
            assert low <= gain_at(stats, a + (b-a)*i/200) <= high
    return 24120


def monitor(halfwidth):
    keys = MON["BINDINGS"]
    pins = dict(zip(keys, ("c"*64, "d"*64, "e"*64), strict=True))
    plan = dict(pins, maxClockOffsetSeconds="0.15", maxMonitorIntervalSeconds="2")
    intervals = []
    for start, stop, level in (("00", "02", 1200), ("03", "05", 1000)):
        intervals.append(dict(startUtc=f"2026-12-04T08:00:{start}Z", endUtc=f"2026-12-04T08:00:{stop}Z",
                              lowerSignal=str(level-halfwidth), upperSignal=str(level+halfwidth)))
    doc = dict(pins, schema=MON["SCHEMA"], maxClockOffsetSeconds="0.15", intervals=intervals)
    raw = json.dumps(doc, sort_keys=True).encode()
    model, error = MON["load"](raw, sha256(raw).hexdigest(), plan)
    return tuple(value for stamp in ("2026-12-04T08:00:00.500Z", "2026-12-04T08:00:03.500Z")
                 for value in model.means(MON["at"](stamp), 1_000_000, error)[:2])


def frames(np, seed):
    rng = np.random.default_rng(seed)
    signal_map = np.linspace(3000, 16000, 640)[None, :]
    shape = (640, 640)
    gain = 1.6
    offset_map = 1800 + np.linspace(-65, 65, shape[0])[:, None]

    def capture(illumination):
        poisson = rng.poisson(signal_map*illumination, size=shape) if illumination else 0
        dark = rng.poisson(1.7, size=shape)
        noise = rng.normal(0, 6, size=shape)
        return np.rint(offset_map + gain*(poisson+dark+noise)).astype(np.uint16)

    return (capture(1.2), capture(1.0)), (capture(0), capture(0))


def numeric(np):
    tight, wide = monitor(0.5), monitor(50)
    cohorts = []
    limit = Fraction(25, 10000)
    for seed in (512, 9171):
        flat, dark = frames(np, seed)
        result = pair(flat, dark, *tight, limit, np)
        stats = pair_moments(flat, dark, np)
        true_ratio = gain_at(stats, Fraction(6, 5))
        assert result["gainLowerADUPerElectron"] <= true_ratio <= result["gainUpperADUPerElectron"]
        assert abs(float(true_ratio)-1.6) < 0.015
        assert result["gainWithoutIlluminationCorrection"] > Fraction(12, 1)
        with refused("F06_GAIN_MONITOR_INTERVAL_TOO_WIDE"):
            pair(flat, dark, *wide, limit, np)
        with refused("F06_GAIN_UNPINNED_MONITOR_BOUNDS"):
            pair(flat, dark, float(tight[0]), *tight[1:], limit, np)
        damaged = flat[0].copy()
        damaged[0, 0] = 65535
        with refused("F06_GAIN_CLIPPING_RAIL"):
            pair((damaged, flat[1]), dark, *tight, limit, np)
        cohorts.append(dict(seed=seed, exactMonitorRatioGain=float(true_ratio),
                            **{key: float(item) for key, item in result.items()}))
    return cohorts


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    import numpy as np
    report = dict(schema="BKL051_F06_MONITOR_GAIN_SENSITIVITY_V1",
                  curveEvaluationsChecked=check_bounds(), cohorts=numeric(np), refusals=6,
                  physicalCameraValidated=False, nativeAdmissionRequested=False)
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False), file=out)
    print(json.dumps(report, sort_keys=True))
