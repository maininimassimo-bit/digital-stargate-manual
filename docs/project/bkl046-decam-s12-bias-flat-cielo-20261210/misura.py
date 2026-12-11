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
PLAN_PIN = "9e427be049e6c91241f138f7740c1b5dfe3f1e4949e96134bc622251befb2e4f"
ZERO_SELECTED_PIN = "a6d2de463a056a78cedf80e41fdec8cd5e60e5ea3b9bba3bc7bb8253cf6c9ee4"


FLAT_SELECTED_PIN = "af4094577a0d94f48e84a9d587c7a3d7e81fa7ac3ba5ddd09a9293d102546239"
MODELS = ("overscan", "bias", "flat", "biasAndFlat")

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


def master_flats(np, fits, bias, folder, selected, stored, expected, amp, zero_map):
    if [row["md5sum"] for row in selected] != [row["archiveMd5"] for row in stored]:
        raise ValueError("Flat roster differs")
    samples, norms = [], []
    for row, item in zip(selected, stored, strict=True):
        name = row["md5sum"] + ".fits"
        path = folder / name
        if item["file"] != name or digest(path) != item["sha256"]:
            raise ValueError("Flat file differs")
        with fits.open(path, memmap=False, disable_image_compression=True) as stored_hdus:
            if len(stored_hdus) != 2 or stored_hdus[1].verify_datasum() != 1:
                raise ValueError("Flat DATASUM differs")
        with fits.open(path, memmap=False) as image:
            h, detector = image[0].header, image["S12"]
            if ((h["OBSTYPE"], h["FILTER"], h["EXPTIME"]) != ("dome flat", row["ifilter"], row["exposure"])
                    or {key: detector.header[key] for key in bias["READOUT"]} != expected):
                raise ValueError("Flat readout or band differs")
            active = detector.data[bias["section"](detector.header["DATASEC"+amp])].astype(np.float32)
            overscan = detector.data[bias["section"](detector.header["BIASSEC"+amp])].astype(np.float32)
            signal = active - np.median(overscan, axis=1, keepdims=True)
        corrected = (signal - zero_map).astype(np.float32)
        valid = np.isfinite(corrected) & (active < 30000) & (signal > 3000) & (corrected > 3000)
        region = np.s_[256:3840, :768] if amp == "A" else np.s_[256:3840, 256:]
        if np.mean(valid[region]) < .90:
            raise ValueError("Flat has insufficient illuminated support")
        medians = [float(np.median(plane[region][valid[region]])) for plane in (signal, corrected)]
        norms.append(medians)
        samples.append([np.where(valid, plane/level, np.nan)
                        for plane, level in zip((signal, corrected), medians, strict=True)])
    cube = np.asarray(samples)
    support = np.count_nonzero(np.isfinite(cube[:, 0]), axis=0) >= 3
    cube[:, :, ~support] = 1
    maps = np.nanmedian(cube, axis=0)
    maps[:, ~support] = np.nan
    return maps, float(np.mean(support)), norms


def main(sky, zero_folder, flat_folder, output):
    zero_definition = HERE.parent / "BKL046-DECam-S12-Bias-Cielo-Stessa-Notte-20261210"
    if (digest(TRIPLETS) != TRIPLET_PIN or digest(HERE / "PROTOCOLLO.md") != PLAN_PIN
            or digest(zero_definition / "selezione.json") != ZERO_SELECTED_PIN):
        raise ValueError("Frozen dependency differs")
    if digest(HERE / "selezione.json") != FLAT_SELECTED_PIN:
        raise ValueError("Frozen flat selection differs")
    triplets = runpy.run_path(str(TRIPLETS))
    old_source = triplets["PREVIOUS"] / "misura.py"
    if digest(old_source) != triplets["SCRIPT"]:
        raise ValueError("Previous aperture code differs")
    old = {"__name__": "pinned_aperture", "__file__": str(old_source)}
    source = old_source.read_text(encoding="utf-8")
    edge = "np.asarray(fluxes).reshape(-1, 3)"
    if source.count(edge) != 1:
        raise ValueError("Unexpected aperture implementation")
    aperture = "            pixels = signal[window]"
    patch = "                patched = pixels - correction[window]"
    if source.count(aperture) != 1 or source.count(patch) != 1:
        raise ValueError("Unexpected aperture correction interface")
    source = source.replace(aperture, aperture + "\n"
        "            if any(flat is not None and not np.isfinite(flat[window]).all() for _, flat in corrections):\n"
        "                continue")
    source = source.replace("            for correction in corrections:", "            for additive, flat in corrections:")
    source = source.replace(patch,
        "                patched = pixels if additive is None else pixels - additive[window]\n"
        "                if flat is not None:\n"
        "                    patched = patched / flat[window]")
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
    same = json.loads((zero_definition / "selezione.json").read_bytes())["records"]
    receipt = (zero_folder / "acquisizione.json").read_bytes()
    released = json.loads(receipt)
    if released["selectionSha256"] != ZERO_SELECTED_PIN:
        raise ValueError("Same-night zero selection differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits

    flat_selection = json.loads((HERE / "selezione.json").read_bytes())["records"]
    flat_receipt = (flat_folder / "acquisizione.json").read_bytes()
    flat_acquired = json.loads(flat_receipt)
    if flat_acquired["selectionSha256"] != FLAT_SELECTED_PIN:
        raise ValueError("Flat receipt differs")
    rows = {}
    for amp in ("A", "B"):
        for group in ("before", "after"):
            data = read_zeros(np, fits, bias, zero_folder, same[group], released["records"][group], expected, amp)
            same_map = same_night_map(np, data, amp)
            flat_pair, available, medians = master_flats(
                np, fits, bias, flat_folder, flat_selection[group], flat_acquired["records"][group], expected, amp, same_map)
            maps = [(same_map, None), (None, flat_pair[0]), (same_map, flat_pair[1])]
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
            summary = triplets["evaluate"](np, pos, flux, MODELS)
            summary["flatMapValidFraction"] = available
            summary["individualFlatMediansAdu"] = medians
            summary["biasWithFlatP95Change"] = summary["p95Spread"]["biasAndFlat"] - summary["p95Spread"]["flat"]
            tests = []
            block = pos[:, 0] // 512
            for index in np.unique(block):
                subset = flux[block != index]
                if len(subset) >= 12:
                    spread = np.quantile(triplets["spread"](np, subset), .95, axis=0)
                    tests.append(float(spread[3] - spread[2]))
            summary["biasWithFlatLeaveOneBlockOutRange"] = [min(tests), max(tests)]
            rows[f"{amp}-{group}"] = summary
    result = {"schema": "BKL046_DECAM_S12_BIAS_WITH_NIGHTLY_FLAT_V1", "protocolSha256": PLAN_PIN,
              "archiveSkyAcquisitionSha256": sha256(sky_receipt).hexdigest(),
              "sameNightZeroAcquisitionSha256": sha256(receipt).hexdigest(),
              "sameNightFlatAcquisitionSha256": sha256(flat_receipt).hexdigest(),
              "comparisons": rows, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "same_night_zeros", "dome_flats", "output"):
        cli.add_argument(name, type=Path)
    params = cli.parse_args()
    main(params.sky, params.same_night_zeros, params.dome_flats, params.output)
