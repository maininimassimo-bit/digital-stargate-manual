"""Measure the 3pxB aperture directly in the COSMOS slit acquisition image."""
from hashlib import md5, sha256
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np
from scipy.ndimage import median_filter

PLATE = "3856a97b6a1e0847313c1656324136d326d1dd768e2e8d69ee139d15d2785b03"
SLIT = "f09cfbf30fd7105bc878fc91cb17f635e43d1f5e04ac30064f5551d62b5f96ef"
NAME = "c4c_210105_033258_fri.fits.fz"
SPECTRA = (
    "c4c_210105_033357_ori.fits.fz",
    "c4c_210105_035600_ori.fits.fz",
)


def get(root, name, pin):
    path = root / name
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name}: wrong SHA-256")
    return path, raw


def trace(image, column):
    profile = np.median(image[:, column-17:column+18], axis=1)
    residual = profile - median_filter(profile, size=31)
    peak = 40 + int(np.argmax(residual[40:-40]))
    y = np.arange(peak-5, peak+6)
    weight = np.maximum(0, residual[y])
    center = (y*weight).sum()/weight.sum()
    above = y[residual[y] > residual[peak] / 2]
    noise = np.median(abs(residual[40:-40] - np.median(residual[40:-40]))) * 1.4826
    return dict(column=column, centerRow=float(center), peakAboveLocalBackground=float(residual[peak]),
                halfHeightSampleCount=len(above), peakToRobustBaselineNoise=float(residual[peak]/noise))


def main(root, output):
    _, plate_raw = get(root, "riscontro-astrometria.json", PLATE)
    plate = json.loads(plate_raw)
    path, slit_raw = get(root, NAME, SLIT)
    run = json.loads((root / "notte-risposta.json").read_bytes())[1:]
    catalog = {row["archive_filename"].rsplit("/", 1)[1]: row for row in run}
    if md5(slit_raw, usedforsecurity=False).hexdigest() != catalog[NAME]["md5sum"]:
        raise ValueError("Archive MD5 differs")
    inputs = []
    with fits.open(path) as slit:
        hdr = slit[0].header
        assert (hdr["OBJECT"],hdr["SLITWHL"],hdr["DISPERSR"]) == ("Slit Image", "3pxB 3pxB", "Open")
        regions = [h.header["CCDSEC"] for h in slit[1:]]
        assert regions == ["[1:1024,1025:3072]", "[1025:2048,1025:3072]"]
        image = np.hstack([h.data[:, :1024].astype(float) for h in slit[1:]])
        for item in plate["frames"]:
            src, _ = get(root, item["file"], item["sha256"])
            with fits.open(src) as reference:
                assert [h.header["CCDSEC"] for h in reference[1:]] == regions
                assert reference[0].header["GCCROTAT"] == hdr["GCCROTAT"]
        for name in SPECTRA:
            with fits.open(root / name) as sci:
                h = sci[0].header
                assert h["SLITWHL"] == hdr["SLITWHL"] and h["GCCROTAT"] == hdr["GCCROTAT"]
                inputs.append(dict(file=name, deltaDecOff=float(h["DECOFF"] - hdr["DECOFF"]),
                                   deltaRaOff=float(h["RAOFF"] - hdr["RAOFF"])))
    traces = [trace(image, x) for x in range(520, 701, 20)]
    assert all(t["peakToRobustBaselineNoise"] > 15 for t in traces)
    assert max(t["centerRow"] for t in traces) - min(t["centerRow"] for t in traces) < 3
    target = []
    x_model = [t["column"] for t in traces]
    y_model = [t["centerRow"] for t in traces]
    for f in plate["frames"]:
        x, y = f["targetXY"]
        assert x_model[0] < x < x_model[-1]
        slit_y = float(np.interp(x, x_model, y_model))
        delta = abs(slit_y-y)
        assert delta > 500 and f["heldOutP90Pixel"] < 3
        target.append(dict(file=f["file"], targetX=x, targetY=y, slitY=slit_y,
                           distanceDetectorPixels=delta, approximateDistanceArcsec=delta*.29))
    report = dict(schema="BKL046_COSMOS_617_SLIT_EXCLUSION_V1", plateReportSha256=PLATE,
                  slitAcquisitionSha256=SLIT, slitAcquisitionArchiveMd5=catalog[NAME]["md5sum"],
                  plateScaleArcsecPerPixelNominal=.29, tracedAperture=traces, target=target,
                  scienceOffsetsRelativeToSlitAcquisition=inputs,
                  targetFallsOutsideObservedSlit=True, extractedSourceSpectrum=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
