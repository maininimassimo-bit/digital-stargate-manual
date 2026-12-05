"""Replay the photometric table on v670 aperture proxies, not PSF measurements."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

SOURCE_SHA = "5467d81fffc775f43382c1cf13c499592159575f330eb4591b997c01edb21887"
V670_SHA = "0473cfd894748cb34585e5956d703a496b2248f97e6ad6b3c4c693da2adb4ea7"


def read_pinned(path, sha):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Hash mismatch: {path}")
    return raw


def table(source):
    start = source.index("      subroutine find_tabctecorr_wfc3uv(")
    stop = source.index("      subroutine test_ctetabcorr", start)
    body = source[start:stop]
    body = "\n".join(line[6:].split("!")[0] for line in body.splitlines() if line.startswith(" "))
    values = {}
    for key, length in (("sky_s", 6), ("dm_sm", 162)):
        match = re.search(rf"\bdata {key}\s*/([^/]+)/", body)
        numbers = tuple(float(x) for x in match[1].split(","))
        if len(numbers) != length:
            raise ValueError(f"Unexpected table dimensions: {key}")
        values[key] = numbers
    sky, dm = values["sky_s"], values["dm_sm"]
    if tuple(sorted(set(sky))) != sky:
        raise ValueError("Non-increasing sky grid")
    return sky, tuple(dm[i:i + len(sky)] for i in range(0, len(dm), len(sky)))


def lerp(a, b, weight):
    return a + weight * (b - a)


def shift(magnitude, background, rows, epoch, sky, dm):
    if not 0 <= rows < 2048 or not 2009.35 <= epoch <= 2021.98:
        raise ValueError("Unsupported epoch or UVIS2 coordinate")
    clipped_sky = max(sky[0], min(background, sky[-1]))
    col = min(sum(clipped_sky > s for s in sky[1:]), len(sky) - 2)
    fraction = (clipped_sky - sky[col]) / (sky[col + 1] - sky[col])
    scaling = rows / 2000 * (epoch - 2009.35) / (2021.98 - 2009.35)
    corrections = [scaling * lerp(row[col], row[col + 1], fraction) for row in dm]
    current = magnitude
    for _ in range(6):
        index_coordinate = -2 * current
        index = max(1, min(int(index_coordinate), len(dm) - 1))
        weight = max(0, min(index_coordinate - index, 1))
        loss = lerp(corrections[index - 1], corrections[index], weight)
        current = magnitude - loss
    return loss


def main():
    source = read_pinned(sys.argv[1], SOURCE_SHA)
    prior = json.loads(read_pinned(sys.argv[2], V670_SHA))
    sky, dm = table(source.decode("ascii", errors="replace"))
    if not math.isclose(shift(-1, -3, 1000, 2021.98, sky, dm), 1.125, abs_tol=1e-12):
        raise AssertionError("Low-background clamp or reference scaling diverged")
    if shift(-8, 4, 1000, 2009.35, sky, dm) != 0:
        raise AssertionError("Installation epoch should yield zero loss")
    frames = {row["filter"]: row for row in prior["frames"]}
    models = {}
    for source_id, filters in prior["measurements"].items():
        models[source_id] = {}
        for band, row in filters.items():
            epoch = 2000 + (frames[band]["mjd"] - 51544.5) / 365.25
            raw_mag = -2.5 * math.log10(row["electrons3px"])
            kwargs = (row["parallelTransferRowsApprox"], epoch, sky, dm)
            loss = shift(raw_mag, row["skyPlusDarkExpTime"], *kwargs)
            other = shift(raw_mag, row["skyPlusDarkDarkTime"], *kwargs)
            models[source_id][band] = dict(
                proxyMagnitude=raw_mag,
                backgroundElectrons=row["skyPlusDarkExpTime"],
                backgroundClampedLow=row["skyPlusDarkExpTime"] < sky[0],
                tableShiftMag=loss,
                tableShiftDarkTimeAlternativeMag=other,
                tableShiftAtSkyKnotsMag=[shift(raw_mag, x, *kwargs) for x in sky],
            )
    ratios = []
    for row in prior["necessaryDifferentialLosses"]:
        sid, numerator = row["sourceId"], row["numerator"]
        denominator = models[sid]["F656N"]["tableShiftMag"]
        num = models[sid][numerator]["tableShiftMag"]
        required = row["requiredDifferentialLossMag"]
        ratios.append(dict(sourceId=sid, numerator=numerator, proxyDifferentialMag=denominator-num,
                           requiredDifferentialMag=required))
    print(json.dumps(dict(schema="BKL046-ngc1850-hst1pass-table-proxy-v671",
                          sourceSha256=SOURCE_SHA, priorSha256=V670_SHA, skyKnots=sky,
                          photometrySource="v670 3-pixel aperture; not an hst1pass PSF fit",
                          arithmetic="double-precision replay of the photometric formula",
                          models=models, ratios=ratios, measuredPsfPhotometry=False,
                          scientificClosures=0), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
