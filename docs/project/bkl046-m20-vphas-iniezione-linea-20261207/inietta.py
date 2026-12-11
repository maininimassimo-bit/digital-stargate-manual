"""Paired coarse-cell injections with measured VPHAS+ backgrounds."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-ZTF-M20-VPHAS-Contrasti-20261207/confronta.py"
OBSERVED = "BKL046-ZTF-M20-VPHAS-Contrasti-20261207/riscontro.json"
LEAKAGE = "BKL046-M20-VPHAS-Risposta-Halpha-20261207/riscontro.json"
PINS = {
    DRIVER: "fead55be2fb5c5852981d25a9f4696b62b58a4b75d172c2a9a6ef02efa3012c3",
    OBSERVED: "d07ed57e8a741aaa43bb0fe02e50864a3defbcad9b49bdfe8cf0385d705b64c2",
    LEAKAGE: "5600828ab112559a1a7b9fbaca65315dade03db8aaca424f45a9257341406f82",
    "protocollo.json": "3879e22686d8d4b8dc92f71668c3e0d41299d8b1273e235216030fd3c464c8ed",
}
HOOK = "            raw = data[:, [2, 3, 5]]"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    raw = (base / name).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], "SOURCE:" + name)
    return raw


def main(root, work, assets):
    source = pinned(root, DRIVER).decode("utf-8-sig")
    previous = json.loads(pinned(root, OBSERVED))
    leakage = json.loads(pinned(root, LEAKAGE))
    protocol = json.loads(pinned(HERE, "protocollo.json"))
    need(source.count(HOOK) == 1 and len(leakage["rows"]) == 162
         and leakage["observedSlopes"] == previous["measurements"]["90"]["nativeNbPerRSlopesByHeldQuadrant"],
         "SOURCE_SCOPE")
    leak_slopes = []
    for row in leakage["rows"]:
        gains = [f/s for f,s in zip(row["fractionsLineRemovedByObservedSlopes"], leakage["observedSlopes"], strict=True)]
        need(max(gains)-min(gains) < 1e-12, "RELATIVE_LINE_GAIN")
        leak_slopes.append(gains[0])
    leaks = dict(zero=0., min162=min(leak_slopes), max162=max(leak_slopes))
    nominal = next(row for row in leakage["rows"] if row["mode"] == "photonBoth"
                   and all(row[name] == 0 for name in
                           ("narrowBandShiftAngstrom","slopeF_lambda","velocityKmS","nii6583ToHalpha")))
    continuum_gain = nominal["modeledNbPerRContinuum"]
    cases, placements = [], []

    def inject(np, x, y, plane, groups, data):
        need(len(x) == previous["measurements"]["90"]["coarseShassaPixels"] == 325, "FIXED_COARSE_SUPPORT")
        nb, red = data[:, 3:5].T
        coords = np.column_stack((x, y))
        scaled = (coords - coords.min(axis=0)) / np.ptp(coords, axis=0)
        nx, ny = scaled.T
        wobble = np.sin(2*np.pi*nx)*np.cos(2*np.pi*ny)
        continuum_shape = 1 + .35*np.cos(2*np.pi*ny) + .25*np.sin(2*np.pi*nx)
        templates = {}

        for group in range(4):
            candidate = coords[groups == group]
            center = candidate[np.argmin(np.sum((candidate - candidate.mean(axis=0))**2,axis=1))]
            placements.append(dict(quadrant=group, centerZtfPixels=center.tolist()))
            offsets = coords-center
            for index, shape in enumerate(protocol["anglesAndWidths"]):
                angle = np.deg2rad(shape["angle"])
                u = offsets[:,0]*np.cos(angle) + offsets[:,1]*np.sin(angle)
                v = -offsets[:,0]*np.sin(angle) + offsets[:,1]*np.cos(angle)
                scale = protocol["scaleZtfPixels"]
                signal = np.exp(-.5*((u/(scale*shape["major"]))**2 + (v/(scale*shape["minor"]))**2))
                templates[group,index] = signal

        def residual(y_values, r_values, method, baseline_coefficients=None):
            residuals = np.empty_like(y_values)
            coefficients = []
            for group in range(4):
                train = groups != group
                design = plane if method == "planeRefit" else np.column_stack((plane, r_values))
                if baseline_coefficients is None:
                    need(np.linalg.matrix_rank(design[train]) == design.shape[1], "MODEL_RANK")
                    coef = np.linalg.lstsq(design[train], y_values[train], rcond=None)[0]
                else:
                    coef = baseline_coefficients[group]
                coefficients.append(coef)
                residuals[~train] = y_values[~train] - design[~train] @ coef
            return residuals, coefficients

        controls = {}
        for method in protocol["fits"]:
            controls[method] = residual(nb, red, method)
        need(np.allclose([coef[-1] for coef in controls["planePlusRFrozen"][1]],
                         leakage["observedSlopes"],rtol=1e-12,atol=1e-12), "OBSERVED_SLOPES_REPLAY")

        for (group,index), shape in templates.items():
            support = shape >= np.exp(-2.)
            count = int(support.sum())
            for amplitude in protocol["amplitudesNbAdu"]:
                truth = amplitude*shape
                signal = truth[support]
                for mode in protocol["continuumModes"]:
                    red_continuum = (np.zeros_like(shape) if mode == "none"
                                     else amplitude*protocol["continuumAmplitudeRPerLineNb"]*continuum_shape)
                    gain = continuum_gain*(1+protocol["colorRelativeAmplitude"]*wobble) if mode == "varyingColor" else continuum_gain
                    y_base = nb + gain*red_continuum
                    r_base = red + red_continuum
                    for leak, r_per_nb in leaks.items():
                        row = dict(quadrant=group, shape=index, amplitudeNbAdu=amplitude,
                                   continuum=mode, rLeakage=leak, support=count)
                        if count < protocol["minimumSupport"]:
                            row["status"] = "INSUFFICIENT_SUPPORT"
                            cases.append(row)
                            continue
                        for method in protocol["fits"]:
                            baseline, coeffs = controls[method]
                            frozen = coeffs if method == "planePlusRFrozen" else None
                            alone, _ = residual(y_base,r_base,method,frozen)
                            together, _ = residual(y_base+truth,r_base+r_per_nb*truth,method,frozen)
                            recovered = (together-alone)[support]
                            metrics = dict(
                                signedFluxRatio=float(recovered.sum()/signal.sum()),
                                shapeProjectionRatio=float(recovered@signal/(signal@signal)),
                                normalizedL2Error=float(np.linalg.norm(recovered-signal)/np.linalg.norm(signal)),
                                continuumOnlyRelativeL2=float(np.linalg.norm((alone-baseline)[support])/np.linalg.norm(signal)))
                            tol = protocol["diagnosticThreshold"]
                            metrics["withinFivePercentOnThreeLineMetrics"] = (
                                abs(metrics["signedFluxRatio"]-1) <= tol
                                and abs(metrics["shapeProjectionRatio"]-1) <= tol
                                and metrics["normalizedL2Error"] <= tol)
                            row[method] = metrics
                        row["status"] = "MEASURED"
                        cases.append(row)

    scope = dict(__name__="m20_vphas_injection", inject=inject)
    hook = "            if threshold == 90:\n                inject(np,x,y,plane,groups,data)\n"
    exec(compile(source.replace(HOOK,hook+HOOK),str(root/DRIVER),"exec"),scope)
    actual = scope["main"](root,work,assets)
    need(actual == previous and len(cases) == 216 and len(placements) == 4, "BASELINE_OR_INJECTION_ROSTER")
    require_all_line = all(row["status"] == "MEASURED" for row in cases)
    return dict(schema="BKL046_M20_VPHAS_PAIRED_INJECTION_V1", pins=PINS, protocol=protocol,
                completeMorphologySupport=require_all_line, rAduPerNbLineAdu=leaks,
                nominalContinuumNbPerR=continuum_gain, placements=placements, cases=cases,
                coarseCellInjectionOnly=True, exactAngularResponseMatched=False,
                scientificClosures=0,nativeExecutions=0)


if __name__ == "__main__":
    report = main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
