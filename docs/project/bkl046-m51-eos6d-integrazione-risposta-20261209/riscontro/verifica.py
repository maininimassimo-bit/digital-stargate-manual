"""Integrate measured response on its native knots and stress wavelength shifts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

from astropy import units as u
from astropy.io.votable import parse
import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
LAB = WORKSPACE / "BKL046-M51-risposta-EOS6D-20261203"


def integrate(wave, flux, camera, shift, hi):
    lab = camera[:, 0] + shift
    if lab[0] > 400 or lab[-1] < hi:
        raise ValueError("Measured response does not span the fixed interval")
    x = np.unique(np.concatenate((wave[(wave >= 400) & (wave <= hi)], lab[(lab > 400) & (lab < hi)])))
    d = np.diff(x)
    spectra = np.asarray([np.interp(x, wave, row) for row in flux])
    points = x[:-1, None] + d[:, None] * np.array([.5-.5/np.sqrt(3), .5+.5/np.sqrt(3)])
    gauss_flux = np.asarray([np.interp(points, wave, row) for row in flux])
    integrals = []
    for channel in (3, 1):
        response = np.interp(x, lab, camera[:, channel])
        f0, f1 = spectra[:, :-1], spectra[:, 1:]
        r0, r1 = response[:-1], response[1:]
        exact = ((2*f0*r0 + f0*r1 + f1*r0 + 2*f1*r1) * d/6).sum(axis=1)
        gauss = ((gauss_flux * np.interp(points, lab, camera[:, channel])).sum(axis=-1)*d/2).sum(axis=1)
        if np.any(exact <= 0):
            raise ValueError("Nonpositive band integral")
        np.testing.assert_allclose(exact, gauss, atol=0, rtol=2e-14)
        integrals.append(exact)
    return -2.5 * np.log10(integrals[0] / integrals[1])


def main(root):
    path = LAB / "verifica.py"
    if sha256(path.read_bytes()).hexdigest() != "fd5310881095e52ece2b9c055f74d99ff85c3ba1f303c08a9875344f8b288d56":
        raise ValueError("Lab response verifier differs")
    api = runpy.run_path(str(path))
    pinned = api["checked"](LAB, {"riscontro.json": "7afcc6dd7188b29474492163672734af3b08446f0931a7b2a561d45761404ff8"})
    historical = json.loads(pinned["riscontro.json"])
    curve, _ = api["replay_curve"](np, api["checked"](LAB, api["CAMERA_PINS"]))
    baseline = api["checked"](root / api["BASELINE"], api["BASELINE_PINS"])
    frozen = json.loads(baseline["riscontro.json"])
    module = runpy.run_path(str(root / api["BASELINE"] / "verifica.py"))
    photometry = module["read_pinned"](root)
    direct, bilinear = (json.loads(photometry[key]) for key in ("direct", "bilinear"))
    stars = frozen["fitIds"] + frozen["testIds"]
    train = np.arange(len(stars)) < len(frozen["fitIds"])
    if len(set(stars)) != 58 or int(train.sum()) != 29:
        raise ValueError("Frozen cohort differs")
    tab = parse(BytesIO(photometry["xp"]), verify="exception").get_first_table()
    param, = [value for value in tab.params if value.name == "spectral"]
    if str(param.unit) != "nm":
        raise ValueError("Spectral unit differs")
    wave = np.asarray(param.value, dtype=float)
    np.testing.assert_array_equal(wave, np.arange(400, 801, 10))
    table = tab.to_table()
    if table["flux"].unit != u.W / (u.m**2*u.nm):
        raise ValueError("Flux unit differs")
    by_id = {str(r["source_id"]): r["flux"] for r in table}
    flux = np.ma.stack([by_id[key] for key in stars]).filled(np.nan)
    frames = {"direct": [f["stars"] for f in direct["frames"]], "bilinear": bilinear["frames"]}
    observed = {method: np.asarray([[f[key]["blueMinusRedMag"] for key in stars] for f in group])
                for method, group in frames.items()}
    draws = np.random.default_rng(frozen["bootstrapSeed"]).integers(29, size=(frozen["bootstrapDraws"], 29))
    support = (wave >= 400) & (wave <= 720)
    grid = wave[support]
    trapezoid = [np.trapezoid(flux[:, support]*np.interp(grid, curve[:, 0], curve[:, c]), grid, axis=1)
                 for c in (3, 1)]
    old_colour = -2.5*np.log10(trapezoid[0]/trapezoid[1])
    for fit in ("offset", "linear"):
        for recipe, data in observed.items():
            error = module["evaluate"](np, old_colour, data, train, fit)[1]
            expected = historical["results"]["irradiance400to720"][fit]["methods"][recipe]["heldOutP90Mag"]
            np.testing.assert_allclose(np.quantile(abs(error), .9, axis=1), expected, atol=1e-14, rtol=0)
    nominal = integrate(wave, flux, curve, 0, 720)
    common_nominal = integrate(wave, flux, curve, 0, 710)
    results = {}
    for label, shift, hi, reference in (("nominal720", 0, 720, old_colour), ("nominal710", 0, 710, nominal),
                                        *((str(s), s, 710, common_nominal) for s in (-10, -5, 5, 10))):
        colour = integrate(wave, flux, curve, shift, hi)
        ref_delta = colour - reference
        corrected = ref_delta - np.median(ref_delta[train])
        fits = {}
        for fit in ("offset", "linear"):
            errors = {name: abs(module["evaluate"](np, colour, data, train, fit)[1])
                      for name, data in observed.items()}
            sampled = [np.quantile(errors[name][:, draws], .9, axis=2) for name in ("direct", "bilinear")]
            fits[fit] = {"p90Mag": {name: np.quantile(err, .9, axis=1).tolist() for name, err in errors.items()},
                         "pairedP05P95BilinearMinusDirect": np.quantile(sampled[1] - sampled[0], [.05, .95], axis=1).T.tolist()}
        results[label] = {"heldOutReferenceShiftP90Mag": float(np.quantile(abs(corrected[~train]), .9)),
                               "fits": fits}
    return {"schema": "BKL046_EOS6D_EXACT_KNOT_INTEGRATION_SHIFT_STRESS_V1",
            "baselineReproduced": True, "quadraturesAgreed": True, "fits": results,
            "fitStars": int(train.sum()), "heldOutStars": int((~train).sum()), "poses": 3,
            "hardwareUncertaintyCalibrated": False, "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))