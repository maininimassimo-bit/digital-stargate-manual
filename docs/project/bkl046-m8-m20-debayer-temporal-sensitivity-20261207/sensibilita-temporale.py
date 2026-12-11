"""Paired exposure deletion on a fixed aperture support in real M8-M20 CFA data."""
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PACKAGES = "O:/BKL046-ACS-WFC-runtime-7.2.0"
sys.path.insert(0, PACKAGES)
import numpy as np
from astropy.io import fits

IMPLEMENTATION = "b189d01f7502656a54b179d760d0d66d8c47f2f0835bf796d32d892db7602aa6"
BASELINE = "055c428c6f6828679ff924b1dd8b6cc91757399f1d302a99004676796b1040ac"

def verified(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: changed bytes")
    return raw

base, target = map(Path, sys.argv[1:])
study = base / "BKL046-CFA-M8-M20-Debayer-Ordine-Reale-20261207"
implementation = verified(study / "debayer-reale.py", IMPLEMENTATION).decode("utf-8-sig")
prefix = implementation[implementation.index("ZIP_PIN="):implementation.index("def experiment")]
exec(compile(prefix, str(study / "debayer-reale.py"), "exec"), globals())
old = json.loads(verified(study / "riscontro.json", BASELINE))

def load_inputs(z):
    index = json.loads(pinned(z, "manifest.json", INDEX_PIN))
    if index["colorPattern"] != "RGGB" or len(index["frames"]) != 14:
        raise ValueError("Unexpected mosaic or exposure count")
    frames = [json.loads(pinned(z, f["manifest"], index["files"][f["manifest"]]))
              for f in index["frames"]]
    if [(f["ordinal"], f["half"]) for f in frames] != [(i+1, i%2) for i in range(14)]:
        raise ValueError("Exposure order or half split changed")
    maps = [{r["star"]: r for r in f["stamps"]} for f in frames]
    if any(m.keys() != old["rows"].keys() for m in maps) or len(old["rows"]) != 53:
        raise ValueError("Changed stellar roster")
    return index["files"], maps

def build(z, entries, files):
    transforms = [np.linalg.inv(np.asarray(row["referenceToFrameAffine"]["mosaic"])) for row in entries]
    center = np.median([(m @ [*row["centerXY"], 1])[:2]
                        for m, row in zip(transforms, entries, strict=True)], axis=0)
    coordinates = np.stack([X.ravel(), Y.ravel(), np.ones(SIZE**2)])
    cubes = np.zeros((2, 3, 2, 7, 2, 2, N, N))
    for i, (row, m) in enumerate(zip(entries, transforms, strict=True)):
        x, y = (m @ coordinates)[:2].reshape(2, SIZE, SIZE) - center[:, None, None]
        taps = geometry(x, y)
        for cal, name in enumerate("AB"):
            stamp, valid = read_stamp(z, row, files, name)
            for color, channel in enumerate(CHANNELS):
                for route, mode in enumerate(MODES):
                    plane, mask = sampled_native(stamp[None], valid, channel, mode)
                    cubes[cal, color, route, i//2, i%2] = deposit(plane, mask, taps)
    return cubes

def normalized(layers):
    return np.divide(layers[..., 1, :, :], layers[..., 0, :, :],
                     out=np.zeros_like(layers[..., 1, :, :]), where=layers[..., 0, :, :]>1e-8)

def analyze(cube, reference):
    output = {cal: {} for cal in "AB"}
    for i, cal in enumerate("AB"):
        for j, channel in enumerate(CHANNELS):
            frames = cube[i, j]
            full = frames.sum(axis=1)
            prior = reference[cal][channel]
            full_support = (full[:, :, 0] > 1e-8).all(axis=(0, 1))
            old_flux = measure(normalized(full).reshape(4, N, N), full_support)
            if old_flux is None:
                if prior["state"] != "INSUFFICIENT_SHARED_APERTURE":
                    raise ValueError("Changed baseline support")
                output[cal][channel] = {"state": "BASELINE_SUPPORT_INSUFFICIENT"}
                continue
            if prior["state"] != "MEASURED":
                raise ValueError("Unexpected baseline status")
            recorded = [item["measuredFlux"] for mode in MODES for item in prior["modes"][mode]]
            np.testing.assert_allclose(old_flux, recorded, rtol=2e-10, atol=1e-8)
            reduced = full[:, None] - frames
            local_checks = []
            for slot in range(7):
                kept = reduced[:, slot]
                shared = full_support & (kept[:, :, 0] > 1e-8).all(axis=(0, 1))
                comparison = np.stack([normalized(full), normalized(kept)], axis=1)
                flux = measure(comparison.reshape(-1, N, N), shared)
                if flux is None:
                    local_checks.append({"state": "PAIR_SUPPORT_INSUFFICIENT"})
                elif (flux <= 0).any():
                    local_checks.append({"state": "NONPOSITIVE_FLUX"})
                else:
                    local_checks.append({"state": "MEASURED", "flux": flux.reshape(2, 2, 2).tolist()})
            common = full_support & (reduced[:, :, :, 0] > 1e-8).all(axis=(0, 1, 2))
            scenarios = np.concatenate([full[:, None], reduced], axis=1)
            photometry = measure(normalized(scenarios).reshape(-1, N, N), common)
            if photometry is None:
                output[cal][channel] = {"state": "TEMPORAL_SUPPORT_INSUFFICIENT", "pairSpecific": local_checks}
                continue
            flux = photometry.reshape(2, 8, 2)
            result = {"commonAperturePixels": int((common & AP).sum()),
                      "commonAnnulusPixels": int((common & RING).sum()), "fluxByScenario": flux.tolist(),
                      "pairSpecific": local_checks}
            if (flux <= 0).any():
                output[cal][channel] = {"state": "NONPOSITIVE_FLUX", **result}
                continue
            output[cal][channel] = {"state": "MEASURED", **result}
    return output

def pair_summary(rows, cal, channel):
    cells = [r[cal][channel]["pairSpecific"] for r in rows.values() if "pairSpecific" in r[cal][channel]]
    outcomes = []
    for slot in range(7):
        selected = [x[slot]["flux"] for x in cells if x[slot]["state"] == "MEASURED"]
        flux = np.asarray(selected)
        disagreement = 200*np.abs(flux[..., 1]-flux[..., 0])/flux.sum(axis=-1)
        p90 = np.percentile(disagreement, 90, axis=0)
        outcomes.append({"stars": len(selected), "fullDebayerMinusDirectPoints": float(p90[1, 0]-p90[0, 0]),
                         "omissionDebayerMinusDirectPoints": float(p90[1, 1]-p90[0, 1])})
    return outcomes

def summarize(rows, cal, channel):
    selected = [r[cal][channel]["fluxByScenario"] for r in rows.values()
                if r[cal][channel]["state"] == "MEASURED"]
    if not selected:
        return {"stars": 0}
    flux = np.asarray(selected)
    disagreement = 200*np.abs(flux[..., 1]-flux[..., 0])/flux.sum(axis=-1)
    p90 = np.percentile(disagreement, 90, axis=0)
    return {"stars": len(selected), "directP90Percent": p90[0].tolist(),
            "debayerFirstP90Percent": p90[1].tolist(), "debayerMinusDirectPoints": (p90[1]-p90[0]).tolist()}

archive = base / "BKL046-CFA-M8-M20-input-calibrati-v2" / "BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip"
with archive.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != old["archiveSha256"] or old["archiveSha256"] != ZIP_PIN:
        raise ValueError("Changed calibrated inputs")
with ZipFile(archive) as z:
    files, maps = load_inputs(z)
    rows = {key: analyze(build(z, [m[key] for m in maps], files), ref)
            for key, ref in old["rows"].items()}
result = {"schema": "BKL046_M8_M20_CFA_PAIRED_EXPOSURE_SENSITIVITY_V1",
          "pins": {"baseline": BASELINE, "implementation": IMPLEMENTATION, "archive": ZIP_PIN, "index": INDEX_PIN},
          "scenarios": [None, *[[i, i+1] for i in range(1, 14, 2)]],
          "fluxArrayAxes": ["route", "scenario", "half"], "routeOrder": list(MODES), "rows": rows,
          "commonSupportAcrossBothRoutesHalvesAndAllScenarios": True,
          "summary": {cal: {ch: summarize(rows, cal, ch) for ch in CHANNELS} for cal in "AB"},
          "summaryPairSpecificSupport": {cal: {ch: pair_summary(rows, cal, ch) for ch in CHANNELS} for cal in "AB"},
          "nativeExecutions": 0, "scientificClosures": 0}
encoded = json.dumps(result, indent=2, allow_nan=False) + "\n"
with target.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(encoded)
