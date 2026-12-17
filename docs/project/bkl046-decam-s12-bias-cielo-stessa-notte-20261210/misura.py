"""Compare same-night S12 zero maps on held-out complete sky triplets."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
TRIPLETS = HERE.parent / "BKL046-DECam-S12-Bias-Terne-Cielo-20261210/misura.py"
TRIPLET_PIN = "f850b315807af084a71ef6ad8c006b8ff73bb330ccc640d6643796acbed8a6da"
PLAN_PIN = "e40f9876374e8c21eb4928641082c00f619716e0bd23b80cc0a903edaef566cb"
SELECTED_PIN = "a6d2de463a056a78cedf80e41fdec8cd5e60e5ea3b9bba3bc7bb8253cf6c9ee4"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_zeros(np, fits, bias, folder, selected, stored, expected, amp):
    if [row["md5sum"] for row in selected] != [row["archiveMd5"] for row in stored]:
        raise ValueError("Same-night zero roster differs")
    planes = {}
    for entry in stored:
        oid = entry["archiveMd5"]
        path = folder / (oid + ".fits")
        if entry["file"] != path.name or digest(path) != entry["sha256"]:
            raise ValueError("Same-night zero digest differs")
        with fits.open(path, memmap=False, disable_image_compression=True) as hdus:
            if len(hdus) != 2 or hdus[1].verify_datasum() != 1:
                raise ValueError("Same-night zero DATASUM differs")
        with fits.open(path, memmap=False) as hdus:
            h, detector = hdus[0].header, hdus["S12"]
            if ((h["OBSTYPE"], h["EXPTIME"]) != ("zero", 0)
                    or {key: detector.header[key] for key in bias["READOUT"]} != expected):
                raise ValueError("Same-night zero readout differs")
            active = detector.data[bias["section"](detector.header["DATASEC"+amp])].astype(np.float32)
            overscan = detector.data[bias["section"](detector.header["BIASSEC"+amp])].astype(np.float32)
            if (active.shape != (4096, 1024) or overscan.shape != (4096, 50)
                    or not np.isfinite(active).all() or np.max(active) >= 30000):
                raise ValueError("Same-night zero geometry or range differs")
            data = active - np.median(overscan, axis=1, keepdims=True)
        planes[amp, oid] = np.median(data.reshape(256, 16, 64, 16), axis=(1, 3))
    return planes


def same_night_map(np, planes, amp):
    rows = np.stack([plane for (amplifier, _), plane in planes.items() if amplifier == amp])
    centered = rows - np.median(rows, axis=(1, 2), keepdims=True)
    tile = np.median(centered, axis=0)
    centers_x = np.arange(64) * 16 + 7.5
    centers_y = np.arange(256) * 16 + 7.5
    across = np.stack([np.interp(np.arange(1024), centers_x, row) for row in tile])
    return np.stack([np.interp(np.arange(4096), centers_y, stripe) for stripe in across.T], axis=1)


def main(sky, old_zeros, zero_folder, output):
    if (digest(TRIPLETS) != TRIPLET_PIN or digest(HERE / "PROTOCOLLO.md") != PLAN_PIN
            or digest(HERE / "selezione.json") != SELECTED_PIN):
        raise ValueError("Frozen dependency differs")
    triplets = runpy.run_path(str(TRIPLETS))
    old_source = triplets["PREVIOUS"] / "misura.py"
    if digest(old_source) != triplets["SCRIPT"]:
        raise ValueError("Previous aperture code differs")
    old = {"__name__": "pinned_aperture", "__file__": str(old_source)}
    source = old_source.read_text(encoding="utf-8")
    edge = "np.asarray(fluxes).reshape(-1, 3)"
    if source.count(edge) != 1:
        raise ValueError("Unexpected aperture implementation")
    exec(compile(source.replace(edge, "np.asarray(fluxes).reshape(-1, 1 + len(corrections))"),
                 str(old_source), "exec"), old)
    bias_file = old["PRIOR"] / "misura.py"
    old["pinned"](bias_file, old["BIAS_SCRIPT"])
    bias = runpy.run_path(str(bias_file))
    expected = json.loads(old["pinned"](old["PRIOR"] / "riscontro.json", old["BIAS_REPORT"]))["readout"]
    selection = json.loads(old["pinned"](triplets["PREVIOUS"] / "selezione.json", old["SELECTION"]))["records"]
    sky_receipt = (sky / "acquisizione.json").read_bytes()
    if sky_receipt != (triplets["PREVIOUS"] / "acquisizione.json").read_bytes():
        raise ValueError("Sky receipt differs")
    same = json.loads((HERE / "selezione.json").read_bytes())["records"]
    receipt = (zero_folder / "acquisizione.json").read_bytes()
    released = json.loads(receipt)
    if released["selectionSha256"] != SELECTED_PIN:
        raise ValueError("Same-night zero selection differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits

    older, planes, identities, old_digest = bias["extract_bias"](old_zeros, np, fits)
    if any(identity != expected for identity in identities):
        raise ValueError("Historical zero readout differs")
    rows = {}
    for amp in ("A", "B"):
        older_maps = old["bias_maps"](np, older, planes, amp)
        for group in ("before", "after"):
            data = read_zeros(np, fits, bias, zero_folder, same[group], released["records"][group], expected, amp)
            maps = [*older_maps, same_night_map(np, data, amp)]
            frames = []
            for item, entry in zip(selection, json.loads(sky_receipt)["records"], strict=True):
                if item["sequence"] != group:
                    continue
                path = sky / (item["md5sum"] + ".fits")
                if entry["file"] != path.name or digest(path) != entry["sha256"]:
                    raise ValueError("Sky file differs")
                with fits.open(path, memmap=False, disable_image_compression=True) as stored:
                    if len(stored) != 2 or stored[1].verify_datasum() != 1:
                        raise ValueError("Sky DATASUM differs")
                with fits.open(path, memmap=False) as hdus:
                    detector = hdus["S12"]
                    if {key: detector.header[key] for key in bias["READOUT"]} != expected:
                        raise ValueError("Sky readout differs")
                    frames.append(old["measure_frame"](np, detector, amp, bias["section"], maps))
            pos, flux, _ = triplets["complete"](np, frames, old["match"])
            rows[f"{amp}-{group}"] = triplets["evaluate"](np, pos, flux, (*old["MODELS"], "sameNight"))
    improvement = all(row["maps"]["sameNight"]["p95Change"] < 0 and
                      max(row["maps"]["sameNight"]["leaveOneBlockOutP95ChangeRange"]) < 0 for row in rows.values())
    result = {"schema": "BKL046_DECAM_S12_SAME_NIGHT_SKY_BIAS_V1", "protocolSha256": PLAN_PIN,
              "archiveSkyAcquisitionSha256": sha256(sky_receipt).hexdigest(),
              "sameNightZeroAcquisitionSha256": sha256(receipt).hexdigest(),
              "differentNightZeroAcquisitionSha256": old_digest, "heldOutReadoutMatched": True,
              "repeatableImprovement": improvement, "comparisons": rows,
              "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "old_zeros", "same_night_zeros", "output"):
        cli.add_argument(name, type=Path)
    params = cli.parse_args()
    main(params.sky, params.old_zeros, params.same_night_zeros, params.output)
