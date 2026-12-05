import hashlib
import itertools
import json
import math
from pathlib import Path

here = Path(__file__).parent
root = here.parent
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, pin):
    content = path.read_bytes()
    if sha(content) != pin:
        raise ValueError(f"Pin differs: {path}")
    return content


loader = root / "BKL046-DECam-S12-raw-instcal-v523/verifica.py"
scope = {"__file__": str(loader)}
raw_code = read_pinned(loader, plan["loaderSha256"])
exec(compile(raw_code.decode().split("plan_bytes = ", 1)[0], str(loader), "exec"), scope)
np, fits, section, verify = (scope[name] for name in ("np", "fits", "section", "verify"))
source = root / "BKL046-DECam-S12-geometria-bias-media10-v536"
receipt = json.loads(read_pinned(source / "acquisizione.json", plan["acquisitionSha256"]))
baseline_path = root / "BKL046-DECam-S12-rumore-bias-v551/riscontro.json"
baseline = json.loads(read_pinned(baseline_path, plan["baselineSha256"]))["results"]
reference = {(r["nightId"], r["pairIndex"]): r for r in baseline}
groups = {}
for row in receipt["records"]:
    groups.setdefault(row["window"], []).append(row)
if len(groups) != 3 or any(len(rows) != 10 for rows in groups.values()):
    raise ValueError("Pinned night coverage differs")
if len({r["archiveMd5"] for rows in groups.values() for r in rows}) != 30:
    raise ValueError("Input exposure reused")


def load(row):
    if any(v != {"checksum": 1, "datasum": 1} for v in row["checksums"]):
        raise ValueError("FITS acquisition checksum differs")
    path = source / row["file"]
    verify(path, row["sha256"])
    with fits.open(path, memmap=False) as image:
        chip = image["S12"]
        head, hdr = image[0].header, chip.header
        if (head["OBSTYPE"] != "zero" or head["EXPTIME"] != 0
                or hdr["CCDNUM"] != 23 or hdr["DETSEC"] != "[10241:12288,18433:22528]"):
            raise ValueError("Unexpected detector or exposure")
        data = chip.data.astype(np.float32)
    rows = slice(*plan["windows"]["rows"])
    cols = slice(*plan["windows"]["localColumns"])
    samples = {}
    for amp in "BA":
        bias = data[section(hdr[f"BIASSEC{amp}"])]
        active = data[section(hdr[f"DATASEC{amp}"])]
        if active.shape != (4096, 1024) or bias.shape != (4096, plan["overscanColumns"]):
            raise ValueError("Unexpected amplifier geometry")
        left, right = np.split(bias[rows], 2, axis=1)
        full, first, last = (np.median(part, axis=1) for part in (bias[rows], left, right))
        raw = active[rows, cols]
        samples[amp] = (raw, raw - full[:, None], full, first, last)
    return samples


def variance(a):
    return float(np.var(a, dtype=np.float64, ddof=1))


def aperture_sums(a, side):
    h, w = a.shape
    return a.reshape(h // side, side, w // side, side).sum(axis=(1, 3), dtype=np.float64)


results = []
for night, rows in sorted(groups.items()):
    for index, (first, last) in enumerate(itertools.batched(rows, 2)):
        ref = reference[(night, index)]
        inputs = [first["archiveMd5"], last["archiveMd5"]]
        if inputs != ref["archiveInputs"]:
            raise ValueError("Baseline inputs differ")
        a, b = load(first), load(last)
        amplifiers = {}
        for amp in "BA":
            raw, corrected, row, left, right = (
                (x.astype(np.float64) - y) / np.sqrt(2) for x, y in zip(a[amp], b[amp], strict=True)
            )
            cells = {}
            for side in plan["sides"]:
                before = aperture_sums(raw, side)
                after = aperture_sums(corrected, side)
                removed = side * row.reshape(-1, side).sum(axis=1)
                removed = np.broadcast_to(removed[:, None], before.shape)
                v_before, v_after, v_removed = map(variance, (before, after, removed))
                cov = float(np.cov(before.ravel(), removed.ravel(), ddof=1)[0, 1])
                expected = ref["amplifiers"][amp]["squareApertures"][str(side)]["observedAduVariance"]
                tol = plan["relativeTolerance"]
                if not math.isclose(v_after, expected, rel_tol=tol):
                    raise ValueError("Baseline corrected variance differs")
                if not math.isclose(v_after, v_before + v_removed - 2*cov, rel_tol=tol):
                    raise ValueError("Variance decomposition failed")
                cells[str(side)] = {
                    "rawAduVariance": v_before,
                    "correctedAduVariance": v_after,
                    "removedRowTermAduVariance": v_removed,
                    "rawRemovedCovarianceAduSquared": cov,
                    "varianceChangeFraction": v_after / v_before - 1,
                    "rawWhiteVarianceRatio": v_before / (variance(raw) * side**2),
                    "correctedWhiteVarianceRatio": v_after / (variance(corrected) * side**2),
                }
            amplifiers[amp] = {
                "overscanHalfRowCorrelation": float(np.corrcoef(left, right)[0, 1]),
                "overscanHalfDifferenceAduVariance": variance(left - right),
                "squareApertures": cells,
            }
        results.append({"nightId": night, "pairIndex": index, "archiveInputs": inputs, "amplifiers": amplifiers})
if len(results) != len(reference) or len(results) != 15:
    raise ValueError("Incomplete comparison")
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha(plan_bytes),
                  "results": results, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
