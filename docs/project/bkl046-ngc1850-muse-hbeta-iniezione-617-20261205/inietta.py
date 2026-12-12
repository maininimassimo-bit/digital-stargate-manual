"""Measure recovery of artificial narrow Hβ emission in the existing MUSE profiles."""
import hashlib
import itertools
import json
from pathlib import Path
import runpy
import sys

import numpy as np


PINS = {
    "residuo.py": "02b8b1829a3895d93d8ce1672ac1b6fa0df5b1f8bb2112f5743a5746996caf34",
    "piano.json": "298cf4ec4488ac0e33676c5d4e2d0060ac2cc91a3186924ca6fb1dc466016461",
    "riscontro-compatto.json": "d5098e943f0c309b37a997550f141985b6b40c296a2ba44ed56cfd29591820c7",
    "apertures": "d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11",
    "deblending": "4a21026fbb7c648aefc342064f5f04aef1dfd7c3e9781766247264fc30a54883",
}
AMPS = (0, 0.125, 0.25, 0.50, 0.75, 1, 1.5, 2)


def read(path, tag):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[tag]:
        raise ValueError(f"{path}: inconsistent SHA-256")
    return raw


def profiles(aperture, deblend, target, select):
    visits, measured, controls = select(aperture, target)
    separated = {row["role"]: row for row in deblend["observations"]}
    for role, sources in measured.items():
        air = np.array(visits[role]["wavelengthAirAngstrom"])
        for design, profile in sources[target].items():
            template = np.median([sources[i][design] for i in controls], axis=0)
            case = dict(role=role, sourceId=target, mode="aperture", training=controls,
                        aperturePixel=design[0], annulusPixel=list(design[1]))
            yield air, profile, template, case
        template = np.median([np.median(list(sources[i].values()), axis=0) for i in controls], axis=0)
        wavelengths = np.array(separated[role]["wavelengthAirAngstrom"])
        exact_indices = np.searchsorted(air, wavelengths)
        assert np.array_equal(air[exact_indices], wavelengths)
        for row in separated[role]["cases"]:
            if row["model"] != "target_plus_three_HST_neighbours" or row["status"] != "MEASURED":
                continue
            design = {k: row[k] for k in ("fitRadiusArcsec", "beta", "backgroundDegree", "nearestRadialDeltaArcsec")}
            case = dict(role=role, sourceId=target, mode="neighbours_separated", training=controls, model=design)
            yield wavelengths, np.array(row["normalizedTargetProfile"]), template[exact_indices], case


def signature(row):
    fields = ("role", "mode", "aperturePixel", "annulusPixel", "model",
              "narrowCenterDeltaAngstrom", "narrowFwhmAngstrom", "coreConstant")
    return json.dumps([row.get(field) for field in fields], sort_keys=True)


def experiment(old, aperture_path, deblend_path, output):
    for name in ("residuo.py", "piano.json", "riscontro-compatto.json"):
        read(old/name, name)
    reference = runpy.run_path(str(old/"residuo.py"))
    plan = json.loads(read(old/"piano.json", "piano.json"))
    target = plan["sourceId"]
    aperture = json.loads(read(aperture_path, "apertures"))
    deblend = json.loads(read(deblend_path, "deblending"))
    old_rows = json.loads(read(old/"riscontro-compatto.json", "riscontro-compatto.json"))["cases"]
    baseline = {signature(row): row for row in old_rows if row["sourceId"] == target}
    assert len(baseline) == 1008
    test = reference["tests"]
    groups = {}
    seen = set()
    for air, flux, template, case in profiles(aperture, deblend, target, reference["select_profiles"]):
        original = test(air, flux, template, plan, case)
        for row in original:
            key = signature(row)
            assert baseline[key] == row and key not in seen
            seen.add(key)
        for center, fwhm in itertools.product(plan["narrowCenterPerturbationAngstrom"], plan["narrowFwhmAngstrom"]):
            delta = air - (plan["approximateAirLineCenterAngstrom"] + center)
            vector = np.exp(-4 * np.log(2) * (delta/fwhm)**2)
            vector /= vector.sum() * np.median(np.diff(air))
            for amplitude in AMPS:
                injected = test(air, flux+amplitude*vector, template, plan, case)
                matched = [r for r in injected if (r.get("narrowCenterDeltaAngstrom"),
                                                   r.get("narrowFwhmAngstrom")) == (center, fwhm)]
                assert len(matched) == 2
                for row in matched:
                    residual = row["signedNarrowResidualAngstrom"]
                    previous = baseline[signature(row)]
                    key = (case["role"], case["mode"], row["coreConstant"], amplitude)
                    groups.setdefault(key, []).append((residual,
                        residual-previous["signedNarrowResidualAngstrom"],
                        row["stellarShiftAngstrom"] != previous["stellarShiftAngstrom"]))
    assert seen == set(baseline)
    summaries = []
    for (role, mode, constant, amp), rows in sorted(groups.items()):
        residuals, recovery, changed = map(list, zip(*rows, strict=True))
        summaries.append(dict(role=role, mode=mode, coreConstant=constant, injectedEquivalentAngstrom=amp,
            models=len(rows), positive=int(sum(x>0 for x in residuals)), minResidual=float(min(residuals)),
            maxResidual=float(max(residuals)), minInjectedResponse=float(min(recovery)),
            maxInjectedResponse=float(max(recovery)), stellarShiftChanged=sum(changed)))
    assert not any(row["positive"] for row in summaries if row["injectedEquivalentAngstrom"] == 0)
    out = dict(schema="BKL046_MUSE_HBETA_PROFILE_INJECTION_617_V1", pins=PINS, baselineCasesReproduced=len(seen),
               artificialCases=sum(r["models"] for r in summaries if r["injectedEquivalentAngstrom"] > 0),
               injectedIntoNormalizedProfiles=True, imageLevelInjection=False,
               noiseResampled=False, lineFluxLimitQualified=False, summaries=summaries)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    experiment(*map(Path, sys.argv[1:]))
