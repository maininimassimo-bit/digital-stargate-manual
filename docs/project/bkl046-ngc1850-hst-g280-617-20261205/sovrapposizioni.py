"""Project the eight calibrated dispersed orders onto both Balmer windows."""
import json
from pathlib import Path
import re
import sys

from astropy.io import fits
import numpy as np
from scipy.optimize import minimize_scalar

import geometria as g


ORDERS = ("+1", "+2", "+3", "+4", "-1", "-2", "-3", "-4")
SENSITIVITIES = (
    g.PIN["WFC3.UVIS.G280.CCD1.p1.sens.2021.fits"],
    "112ea850e05cc6b8f94c033f8f206b6ad4e2ec52f93866e5fdd498acb1eecbad",
    "b89566f8104b891cc921a15609845f98d49c64b78f35fa9d228df22c808e602e",
    "c817ff89cdbf538eb56dce87fcaf4e344bae4230bf545622e1af92d63e94239a",
    g.PIN["WFC3.UVIS.G280.CCD1.m1.sens.2021.fits"],
    "14aa0a6f23f85f23202bbe07a06871658bb3c78f564d603ca81ad5aec6205aa4",
    "72b1eec8c86e71ff398a9e78e1acae4878268828ce589c349885c38651beb884",
    "7e5109f595a23db171dc6ff9556da16c6bd92e91a293c65ca648eba79bb32413",
)


def config(path):
    groups = {}
    for line in path.read_text().splitlines():
        terms = line.split()
        match = re.fullmatch(r"(DISP[XYL])_([+-][1-4])_(\d+)", terms[0]) if terms else None
        if match:
            axis, order, index = match.groups()
            values = [float(v) for v in terms[1:]]
            assert len(values) in (1, 6)
            groups.setdefault((order, axis), {})[int(index)] = values
    assert set(groups) == {(o, a) for o in ORDERS for a in ("DISPX", "DISPY", "DISPL")}
    for rows in groups.values():
        assert sorted(rows) == list(range(len(rows)))
    return {pair: [rows[i] for i in range(len(rows))] for pair, rows in groups.items()}


def load_response(root):
    curves = {}
    for order, digest in zip(ORDERS, SENSITIVITIES, strict=True):
        tag = ("p" if order[0] == "+" else "m") + order[1]
        name = f"WFC3.UVIS.G280.CCD1.{tag}.sens.2021.fits"
        g.PIN[name] = digest
        with fits.open(g.pinned(root, name)) as f:
            w = f[1].data["WAVELENGTH"].astype(float)
            s = f[1].data["SENSITIVITY"].astype(float)
            assert np.all(np.diff(w) > 0) and s.max() > 0
            curves[order] = (w, s)
    return curves


def intersections(models, responses, sources, target, center, origin, samples):
    t = np.linspace(0, 1, samples)
    results = []
    for rank, (peak, source) in enumerate(sources, 1):
        for order in ORDERS:
            if order == "-1" and np.linalg.norm(source-target) <= 4:
                continue
            px, py, pl = g.polynomial(models, order, source)
            w, s = responses[order]

            def sensitivity(value):
                wavelength = np.polynomial.polynomial.polyval(value, pl)
                return np.interp(wavelength, w, s, left=0, right=0)

            def distance(value):
                dx = np.polynomial.polynomial.polyval(value, px) + source[0] - center[0]
                dy = np.polynomial.polynomial.polyval(value, py) + source[1] - center[1]
                return np.hypot(dx, dy)

            sampled = np.where(sensitivity(t) > s.max()/100, distance(t), np.inf)
            i = int(sampled.argmin())
            if sampled[i] > 4:
                continue
            left, right = t[max(i-1, 0)], t[min(i+1, len(t)-1)]
            fit = minimize_scalar(distance, bounds=(left, right), method="bounded",
                                  options={"xatol": 1e-13})
            choice = fit.x if fit.success and sensitivity(fit.x) > s.max()/100 and fit.fun <= sampled[i] else t[i]
            d = float(distance(choice))
            if d <= 3:
                results.append(dict(order=order, rankF606W=rank, peakElectron=float(peak),
                    xyDirect=(source-origin).tolist(), distancePixel=d,
                    interloperVacuumAngstrom=float(np.polynomial.polynomial.polyval(choice, pl)),
                    relativeToOrderPeakResponse=float(sensitivity(choice)/s.max())))
    return sorted(results, key=lambda row: row["distancePixel"])


def main(root, output):
    models = config(g.pinned(root, "incrocio-stsci.txt"))
    assert models == config(g.pinned(root, "UVIS_G280_CCD1_V2.conf"))
    responses = load_response(root)
    g.PIN["riscontro.json"] = "4367454e2789654fe5590e8b9526a227743dd205b03a766e08af0cd90f57b421"
    with g.pinned(root, "riscontro.json").open() as f:
        baseline = json.load(f)
    origin = np.array(baseline["pixelOriginFullChip"])
    target = np.array(baseline["targetPeakInDirectXY"]) + origin
    with fits.open(g.pinned(root, "ibch01vgq_flt.fits")) as direct:
        sources = g.project_centres(models, direct, origin)
        target_like = [row for row in sources if np.linalg.norm(row[1]-target) <= 4]
        if not target_like:
            sources.append((0.0, target))
    with fits.open(g.pinned(root, "ibch01vhq_flt.fits")) as grism:
        windows = {}
        for label in ("HbetaBlue", "Hbeta", "HbetaRed", "Halpha"):
            xy = np.array(baseline["firstOrders"]["-1"][label]["positionInGrismXY"])
            center = xy + origin
            result = intersections(models, responses, sources, target, center, origin, 1001)
            finer = intersections(models, responses, sources, target, center, origin, 2001)
            assert [(a["order"], a["rankF606W"]) for a in result] == [
                (a["order"], a["rankF606W"]) for a in finer]
            assert all(abs(a["distancePixel"]-b["distancePixel"]) < .1 for a, b in zip(result, finer))
            x, y = np.rint(xy).astype(int)
            dq = grism["DQ"].data[y-1:y+2,x-2:x+3]
            flags, counts = np.unique(dq, return_counts=True)
            windows[label] = dict(xy=xy.tolist(), coreDqCounts={str(int(k)):int(n) for k,n in zip(flags, counts)},
                                  traces=finer)
    out = dict(schema="BKL046_NGC1850_HST_G280_617_ORDER_OVERLAP_V1",
               inputPins=g.PIN, comparedCalibrations=len(models), testedOrders=list(ORDERS),
               sources=len(sources), targetPeakElectron=None if not target_like else target_like[0][0],
               thresholdRelativeToEachOrderPeak=.01, searchRadiusPixels=3, windows=windows,
               zerothOrderModelled=False, outsideDirectSubarrayModelled=False,
               contaminationFluxMeasured=False, spectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
