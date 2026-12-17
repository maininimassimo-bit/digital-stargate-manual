"""Replay frozen N11B kernels with disjoint background annuli."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "BKL046-N11B-ACS-Kernel-Aperture-20261210"
PIN = "ade59c0c1acae3d3a14e7bf909933f63726f3bb592bf5ad9fc042563db25f7f7"
REPORT = "40d4ad8f9bca6112fff0b2bacfe8add576a2fda31e05a44ed17a6ac8ec724ad2"
PLAN = "bb5b347c9f2e1bc56c83deaeb4517afeb124aa239dc0cab82b73ab0401721955"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def evaluate(api, frozen, arrays, mask):
    np = api["np"]
    prefix = f"{frozen['filter']}_{frozen['alignment']}"
    masks = [arrays[f"{prefix}_{visit}_valid"] for visit in ("02", "01")]
    profiles = []
    backgrounds = []
    for visit, covered in zip(("02", "01"), masks, strict=True):
        image = arrays[f"{prefix}_{visit}"]
        outer = mask & covered
        design = api["PLANE"][outer]
        if int(outer.sum()) < 30:
            return {"status": "insufficient-background", "visit": visit, "pixels": int(outer.sum())}
        rough = np.linalg.lstsq(design, image[outer], rcond=None)[0]
        error = image[outer] - design @ rough
        med = np.median(error)
        mad = 1.4826 * np.median(np.abs(error - med))
        keep = np.abs(error - med) <= 3 * mad if mad > 0 else np.ones(len(error), dtype=bool)
        accepted = int(keep.sum())
        if accepted < 30:
            return {"status": "insufficient-background", "visit": visit, "pixels": accepted}
        plane = np.linalg.lstsq(design[keep], image[outer][keep], rcond=None)[0]
        signal = np.where(covered, image - api["PLANE"] @ plane, 0)
        norm = signal[api["REFERENCE"]].sum()
        if norm <= 0:
            return {"status": "nonpositive-reference", "visit": visit, "pixels": accepted}
        profiles.append(signal / norm)
        backgrounds.append({"visit": visit, "pixels": accepted})
    source, target = profiles
    valid, target_valid = masks
    kernel = np.sum(np.asarray(frozen["kernelWeightByRing"])[:, None, None] * api["BASIS"], axis=0)
    convolved = api["convolve2d"](source, kernel, mode="same", boundary="fill")
    invalid = api["convolve2d"]((~valid).astype(np.int32), (kernel != 0).astype(np.int32),
                                mode="same", boundary="fill", fillvalue=1)
    apertures = {}
    for radius in api["RADII"]:
        region = api["SQUARED"] <= radius * radius
        if (invalid[region] > 0).any() or not target_valid[region].all():
            apertures[str(radius)] = {"status": "invalid-kernel-support"}
            continue
        expected, before, after = (float(array[region].sum()) for array in (target, source, convolved))
        if expected <= 0:
            apertures[str(radius)] = {"status": "nonpositive-reference"}
            continue
        initial, final = before / expected - 1, after / expected - 1
        apertures[str(radius)] = {"status": "measured", "identityRelativeFluxError": initial,
                                  "kernelRelativeFluxError": final,
                                  "kernelImprovedAbsoluteFluxError": abs(final) < abs(initial) - 1e-12}
    l2_before, l2_after = api["residual"](source, target), api["residual"](convolved, target)
    return {"status": "measured", "background": backgrounds, "apertures": apertures,
            "identityL2RelativeResidual": l2_before, "kernelL2RelativeResidual": l2_after,
            "l2ImprovedAtLeastFivePercent": l2_after <= .95 * l2_before}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "runtime", "scipy", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.runtime), str(args.scipy)]
    source = PARENT / "misura.py"
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    api = {"__name__": "pinned_aperture", "__file__": str(source)}
    exec(compile(checked(source, PIN), str(source), "exec"), api)
    report = json.loads(checked(PARENT / "riscontro.json", REPORT))
    frozen = json.loads(checked(args.archive / "riscontro.json", api["FROZEN_SHA"]))
    data = {}
    for name, pin in frozen["arrayPins"].items():
        with api["np"].load(BytesIO(checked(args.archive / name, pin)), allow_pickle=False) as archive:
            data[Path(name).stem.removeprefix("immagini-")] = {key: archive[key] for key in archive.files}
    rows = []
    radius = api["SQUARED"]
    for observed, baseline in zip(frozen["rows"], report["rows"], strict=True):
        arrays = data[observed["heldOutSourceId"]]
        if api["analyze"](arrays, observed) != baseline:
            raise ValueError("Frozen aperture results did not reproduce")
        alternatives = {"6-to-8": evaluate(api, observed, arrays, (radius >= 36) & (radius < 64)),
                        "8-to-10": evaluate(api, observed, arrays, (radius >= 64) & (radius <= 100))}
        rows.append({"filter": observed["filter"], "alignment": observed["alignment"],
                     "heldOutSourceId": observed["heldOutSourceId"], "baseline": baseline,
                     "backgroundAlternatives": alternatives})
    result = {"schema": "BKL046_N11B_ACS_PSF_BACKGROUND_ANNULI_V1", "protocolSha256": PLAN,
              "v447ReportSha256": REPORT, "sourcePins": frozen["arrayPins"], "rows": rows,
              "independentNewStars": 0, "nativeExecutions": 0, "scientificClosure": False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
