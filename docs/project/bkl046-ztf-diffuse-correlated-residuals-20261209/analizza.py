"""Replay paired ZTF detector-coordinate visit residuals over a fixed design."""
from csv import DictReader
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
plan_pin = "da5e5d2208623ce62faba81e869e880310e9a13e4956dd4103caf7fa089828c7"
plan = json.loads(verified(root / "protocollo.json", plan_pin))
sys.path.insert(0, sys.argv[1])
import numpy as np
from astropy.io import fits


def load_visits():
    base = Path(plan["cohortDirectory"])
    manifest = json.loads(verified(base / "acquisizione.json", plan["acquisitionSha256"]))
    amendment_pin = "c601bbcee61200afafb05d3ec42ba31e771dcf0315092c790944946a5b041e62"
    amendment = json.loads(verified(root / "chiarimento-coordinate.json", amendment_pin))
    if amendment["protocolSha256"] != plan_pin:
        raise ValueError("Coordinate clarification refers to another protocol")
    catalog = verified(base / "metadati.csv", amendment["metadataSha256"]).decode("utf-8-sig")
    requested = {night for pair in plan["pairs"] for night in pair}
    metadata = {}
    for row in DictReader(catalog.splitlines()):
        night = row["filefracday"]
        if night in requested:
            if night in metadata:
                raise ValueError(f"Duplicate metadata: {night}")
            metadata[night] = row
    members = {(x["referenceId"], x["role"]): x for x in manifest["inputs"]}
    visits = []
    for night in (night for pair in plan["pairs"] for night in pair):
        pair = [members[night, role] for role in ("science", "mask")]
        channels = []
        headers = []
        for record in pair:
            blob = verified(base / "ritagli" / record["path"], record["sha256"])
            with fits.open(BytesIO(blob), memmap=False) as image:
                channels.append(image[0].data.copy())
                headers.append(image[0].header.copy())
        science, mask = channels
        if science.shape != mask.shape or tuple(reversed(pair[0]["header"]["shape"])) != science.shape:
            raise ValueError(f"Unexpected image shape: {night}")
        row = metadata[night]
        keys = ("CRPIX1", "CRPIX2", "CRVAL1", "CRVAL2", "CD1_1", "CD1_2", "CD2_1", "CD2_2")
        np.testing.assert_allclose([headers[0][key] for key in keys], [headers[1][key] for key in keys],
                                   rtol=0, atol=1e-10)
        catalog_keys = ("crval1", "crval2", "cd11", "cd12", "cd21", "cd22")
        np.testing.assert_allclose([headers[0][key] for key in keys[2:]],
                                   [float(row[key]) for key in catalog_keys], rtol=0, atol=1e-8)
        offset = np.array([float(row[key.lower()]) - headers[0][key] for key in keys[:2]])
        rounded = np.rint(offset).astype(int)
        np.testing.assert_allclose(offset, rounded, rtol=0, atol=1e-6)
        x, y = rounded
        h, w = science.shape
        visits.append((x, y, x + w, y + h, science, mask))
    return visits


def detector_cells(visits):
    step = plan["cellPx"]
    x_min, y_min = (max(visit[i] for visit in visits) for i in (0, 1))
    x_max, y_max = (min(visit[i] for visit in visits) for i in (2, 3))
    rows = []
    for y in range(((y_min + step - 1) // step) * step, y_max - step + 1, step):
        for x in range(((x_min + step - 1) // step) * step, x_max - step + 1, step):
            patches = []
            valid = np.ones((step, step), dtype=bool)
            for x0, y0, _, _, science, mask in visits:
                location = np.s_[y-y0:y-y0+step, x-x0:x-x0+step]
                patch = science[location]
                patches.append(patch)
                valid &= np.isfinite(patch) & (mask[location] == 0)
            if np.any(valid):
                rows.append([x + step / 2, y + step / 2, np.mean(valid), *[np.median(patch[valid]) for patch in patches]])
    return np.array(rows, dtype=float)


def adjacent_correlations(xy, values):
    step = plan["cellPx"]
    index = {tuple(cell): i for i, cell in enumerate(xy)}
    result = {}
    for axis, offset in (("x", (step, 0)), ("y", (0, step))):
        pairs = [(i, index[x+offset[0], y+offset[1]]) for i, (x, y) in enumerate(xy)
                 if (x+offset[0], y+offset[1]) in index]
        left, right = np.array(pairs).T
        result[axis] = {"pairs": len(pairs), "pearson": float(np.corrcoef(values[left], values[right])[0, 1])}
    return result


def compare(samples, train, test, design, truth):
    clean = design[:, :2] @ truth
    fitted, _, rank, singular = np.linalg.lstsq(design[train], (clean[:, None] + samples)[train], rcond=None)
    if rank != design.shape[1]:
        raise ValueError("Design is rank deficient")
    error = fitted[:2] - truth[:, None]
    held = design[test, :2] @ error
    values = np.vstack([np.abs(error), np.sqrt(np.mean(held**2, axis=0))])
    return {"condition": float(singular[0] / singular[-1]),
            "signedErrors": error[:, 0].tolist(),
            "metrics": {name: {"observedLayout": float(row[0]),
                               "shuffledP50": float(np.median(row[1:])),
                               "shuffledP95": float(np.quantile(row[1:], .95)),
                               "fractionShuffledAtLeastObserved": float(np.mean(row[1:] >= row[0]))}
                        for name, row in zip(("absAdditiveDN", "absGainDN", "heldTrueComponentRmseDN"), values)}}


def cohort(cells, threshold):
    xy_visits = cells[cells[:, 2] >= threshold]
    xy, level = xy_visits[:, :2], xy_visits[:, 3:]
    if len(xy) < plan["minCells"]:
        return {"threshold": threshold, "commonCells": len(xy), "status": "INSUFFICIENT_CELLS"}
    centered = xy - np.median(xy, axis=0)
    plane = np.column_stack((np.ones(len(xy)), centered / 512))
    delta = level[:, [1, 3]] - level[:, [0, 2]]
    spatial = delta - plane @ np.linalg.lstsq(plane, delta, rcond=None)[0]
    prng = np.random.default_rng(plan["method"]["seed"])
    replicas = plan["method"]["replicates"]
    replays = []
    for residual in spatial.T:
        shuffled = np.column_stack([prng.permutation(residual) for _ in range(replicas)])
        if not np.all(np.sort(shuffled, axis=0) == np.sort(residual)[:, None]):
            raise ValueError("Replays differ in their marginal distribution")
        replays.append(np.column_stack((residual, shuffled)))
    samples = np.concatenate(replays)
    local = np.median(level, axis=1)
    local /= np.median(local)
    wave = np.sin(np.sum(xy, axis=1) * (2 * np.pi / plan["design"]["periodPx"]))
    region = (centered[:, 0] >= 0).astype(int) + 2 * (centered[:, 1] >= 0).astype(int)
    counts = np.bincount(region, minlength=4)
    if min(counts) < plan["minPerSector"]:
        return {"threshold": threshold, "commonCells": len(xy), "sectorCounts": counts.tolist(),
                "status": "INSUFFICIENT_SECTOR_CELLS"}
    truth = np.array(plan["design"]["coefficients"])
    cases = []
    for factors in plan["design"]["factors"]:
        design = np.block([[wave[:, None], (wave * local * factors[0])[:, None], plane, np.zeros_like(plane)],
                           [wave[:, None], (wave * local * factors[1])[:, None], np.zeros_like(plane), plane]])
        restored = np.linalg.lstsq(design, design[:, :2] @ truth, rcond=None)[0]
        if not np.allclose(restored[:2], truth, rtol=0, atol=1e-8):
            raise ValueError("Noiseless replay did not recover its injected coefficients")
        sectors = []
        for code in range(4):
            test = np.tile(region == code, 2)
            if np.count_nonzero(test) // 2 < plan["minPerSector"]:
                raise ValueError("Insufficient common cells in sector")
            sectors.append({"sector": code, "testCells": int(np.count_nonzero(test) // 2),
                            **compare(samples, ~test, test, design, truth)})
        cases.append({"factors": factors, "sectors": sectors})
    return {
        "schema": plan["schema"], "protocolSha256": plan_pin, "acquisitionSha256": plan["acquisitionSha256"],
        "numpyVersion": np.__version__, "astropyVersion": sys.modules["astropy"].__version__,
        "commonCells": len(xy), "shufflesPerDesign": replicas, "marginalsVerified": True, "coordinateClarificationSha256": "c601bbcee61200afafb05d3ec42ba31e771dcf0315092c790944946a5b041e62",
        "residuals": [{"pair": pair, "rmsDN": float(np.sqrt(np.mean(values**2))),
                       "adjacent": adjacent_correlations(xy, values)}
                      for pair, values in zip(plan["pairs"], spatial.T)],
        "cases": cases, "threshold": threshold, "status": "MEASURED",
    }


sensitivity_pin = "45482e12a847918f619c4aec618161ac5030f8b4a8194a8e4403943c8a79e7b2"
sensitivity = json.loads(verified(root / "protocollo-sensibilita.json", sensitivity_pin))
if sensitivity["protocolSha256"] != plan_pin:
    raise ValueError("Sensitivity refers to a different primary protocol")
cells = detector_cells(load_visits())
primary = cohort(cells, plan["minGood"])
if primary["status"] == "MEASURED":
    raise ValueError("Expected primary support refusal no longer reproduces")
receipt = {"schema": sensitivity["schema"], "protocolSha256": plan_pin,
           "sensitivitySha256": sensitivity_pin, "primary": primary,
           "sensitivity": [cohort(cells, t) for t in sensitivity["sensitivityThresholds"]],
           "nativeExecutions": 0, "scientificClosures": 0}
with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, indent=2, allow_nan=False, sort_keys=True) + "\n")

