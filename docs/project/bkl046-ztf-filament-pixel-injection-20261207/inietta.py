"""Measure paired diffuse-source attenuation with controlled injections before ZTF cell medians."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

PRIOR_ENGINE = "a0c7ed075d04470b780516b499b29dda6142bba0f6321df5839ec780ea83b5b7"
PRIOR_PROTOCOL = "f224200a455d0de2b4dfec61ba57b68bdc86208f5d1d23a65ef8f7ddb60c034d"
PRIOR_RESULT = "b21a967e9726f2fe98df80ffcb3265d819a18f2151ce55650539c9bbcb6a369a"
WIDTHS = (24, 64, 160)
AMPLITUDES = (4, 16)
ANGLE = 30
ALONG = 180

def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw

source, previous, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
import astropy
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
    raise ValueError("Unexpected scientific runtime")
warnings.filterwarnings("ignore", category=FITSFixedWarning)

engine = previous / "misura.py"
code = verified(engine, PRIOR_ENGINE).decode("utf-8-sig")
helpers = {}
exec(compile(code[:code.index("def main(")], str(engine), "exec"), helpers)
protocol = json.loads(verified(previous / "protocollo.json", PRIOR_PROTOCOL))
prior = json.loads(verified(previous / "riscontro.json", PRIOR_RESULT))
acquisition = json.loads(helpers["checked"](source / "acquisizione-v3.json", helpers["ACQUISITION"]))

def plane_basis(x, y):
    return np.column_stack((np.ones(len(x)), (x-x.mean())/np.ptp(x), (y-y.mean())/np.ptp(y)))

def filament(x, y, center, width):
    a = np.deg2rad(ANGLE)
    dx, dy = x-center[0], y-center[1]
    u = (np.cos(a)*dx + np.sin(a)*dy) / ALONG
    v = (-np.sin(a)*dx + np.cos(a)*dy) / width
    return np.exp(-.5 * (u*u+v*v))

def maps(visits):
    size = protocol["cellPx"]
    half = size//2
    _, anchor, data, _ = visits[0]
    h, w = data.shape
    yy, xx = np.meshgrid(np.arange(half, h-half+1, size), np.arange(half, w-half+1, size), indexing="ij")
    x, y = xx.ravel(), yy.ravel()
    sky = anchor.pixel_to_world(x, y)
    sky_x = anchor.pixel_to_world(x+half, y)
    sky_y = anchor.pixel_to_world(x, y+half)
    sky_xy = anchor.pixel_to_world(x+half, y+half)
    nights, closure = [], []
    for _, wcs, science, dq in visits:
        center = np.stack(wcs.world_to_pixel(sky), axis=-1)
        along_x = np.stack(wcs.world_to_pixel(sky_x), axis=-1)
        along_y = np.stack(wcs.world_to_pixel(sky_y), axis=-1)
        corner = np.stack(wcs.world_to_pixel(sky_xy), axis=-1)
        jac = np.stack((along_x-center, along_y-center), axis=-1) / half
        entries, errors = {}, []
        for i, (q, m) in enumerate(zip(center, jac, strict=True)):
            if not np.isfinite(q).all() or not np.isfinite(m).all():
                continue
            px, py = map(round, q)
            if not (half <= px <= science.shape[1]-half and half <= py <= science.shape[0]-half):
                continue
            region = np.s_[py-half:py+half, px-half:px+half]
            patch = science[region]
            good = np.isfinite(patch) & (dq[region] == 0)
            if good.sum() < protocol["minDqZeroFiniteFraction"]*size**2:
                continue
            iy, ix = np.nonzero(good)
            values = patch[good].astype(float)
            visits_xy = np.column_stack((px-half+ix-q[0], py-half+iy-q[1]))
            reference_xy = visits_xy @ np.linalg.inv(m).T + [x[i], y[i]]
            errors.append(float(np.linalg.norm(corner[i] - along_x[i] - along_y[i] + q)))
            entries[i] = (reference_xy.T, values)
        nights.append(entries)
        closure.append(max(errors))
    common = sorted(set.intersection(*(set(n) for n in nights)))
    if max(closure) > .05:
        raise ValueError("Local WCS linearization fails cross-term check")
    return x, y, common, nights, closure

def fit_response(actual, design, train, aperture):
    trained = design[train]
    if train.sum() < 12 or np.linalg.matrix_rank(trained) != design.shape[1]:
        return {"state": "TRAINING_SUPPORT_INSUFFICIENT"}
    # The mask and linear fit are identical with and without injection. The difference
    # equals fitting the measured median increments directly.
    coeff = np.linalg.lstsq(trained, actual[:, train].T, rcond=None)[0]
    residual = actual-(design @ coeff).T
    return {"state": "MEASURED", "fluxRatioByNight": (residual[:, aperture].sum(axis=1) /
                                                       actual[:, aperture].sum(axis=1)).tolist()}

def analyze(field, visits):
    x, y, common, nights, closure = maps(visits)
    base = prior["fields"][field]
    if len(common) != base["commonCells"] or [len(n) for n in nights] != base["validByNight"]:
        raise ValueError("Prior DQ support differs")
    xs, ys = x[common], y[common]
    locations = {"commonCenter": [float(np.median(xs)), float(np.median(ys))],
                 "commonLowX": [float(np.percentile(xs, 10)), float(np.median(ys))]}
    affine = plane_basis(xs, ys)
    outputs = {}
    for location, center in locations.items():
        for width in WIDTHS:
            expected = filament(xs, ys, center, width)
            aperture = expected >= np.exp(-2.)
            full = filament(x, y, center, width)
            full_aperture = full >= np.exp(-2.)
            protected = expected < np.exp(-3.125)
            row = {"centerXY": center, "apertureCommonCells": int(aperture.sum()),
                   "apertureInFieldCells": int(full_aperture.sum()),
                   "templateApertureFluxFractionCovered": float(expected[aperture].sum()/full[full_aperture].sum()),
                   "maskedTrainingCells": int(protected.sum()), "amplitudes": {}}
            for amplitude in AMPLITUDES:
                if aperture.sum() < 4:
                    row["amplitudes"][str(amplitude)] = {"state": "APERTURE_SUPPORT_INSUFFICIENT"}
                    continue
                actual = np.asarray([[np.median(raw + amplitude*filament(*xy, center, width)) - np.median(raw)
                                      for xy, raw in (n[i] for i in common)] for n in nights])
                if actual.min() < -1e-10 or np.max(actual) > amplitude + 1e-10:
                    raise ValueError("Median increment violates injection bounds")
                all_train = np.ones(len(xs), dtype=bool)
                row["amplitudes"][str(amplitude)] = {
                    "state": "MEASURED",
                    "medianIncrementRelativeToCenterTemplateByNight": (
                        actual[:, aperture].sum(axis=1)/(amplitude*expected[aperture].sum())).tolist(),
                    "constantAllCells": fit_response(actual, affine[:, :1], all_train, aperture),
                    "affineAllCells": fit_response(actual, affine, all_train, aperture),
                    "affineTruthMask": fit_response(actual, affine, protected, aperture),
                }
            outputs[f"{location}/{width}px"] = row
    return {"commonCells": len(common), "wcsCrossTermMaxByNightPixels": closure,
            "nightIds": [v[0] for v in visits], "cases": outputs}

fields = {}
for field in protocol["fields"]:
    roster = {}
    for record in acquisition["inputs"]:
        if record["field"] == field:
            roles = roster.setdefault(record["referenceId"], {})
            if record["role"] in roles:
                raise ValueError("Duplicate observation file")
            roles[record["role"]] = record
    visits = helpers["read_visits"](source, field, roster, fits, WCS, np)
    fields[field] = analyze(field, visits)
receipt = {"schema": "BKL046_ZTF_DIFFUSE_FILAMENT_PAIRED_PIXEL_INJECTION_V1",
           "pins": {"priorEngine": PRIOR_ENGINE, "priorProtocol": PRIOR_PROTOCOL, "priorResult": PRIOR_RESULT,
                    "acquisition": helpers["ACQUISITION"]}, "fields": fields,
           "parameters": {"crossSigmaPx": WIDTHS, "alongSigmaPx": ALONG,
                          "angleDegrees": ANGLE, "peakDn": AMPLITUDES},
           "injectedIntoOriginalScienceSamplesBeforeCellMedian": True,
           "maskIsTruthAwareControl": True, "physicalNoiseModelValidated": False,
           "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")
