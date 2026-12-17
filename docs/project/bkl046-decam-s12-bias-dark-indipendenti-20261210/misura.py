"""Transfer a centered dark map with and without the independently measured bias change."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-DECam-S12-Bias-Stessa-Notte-20261210"
BIAS_SCRIPT = "fc190a59b463ca765face958b0c11a9b74e443f954ee5560772a962c29c66209"
BIAS_REPORT = "b94744f8d06af17237e7cb44b0976013a383389e6de74ada37d8c0f2d74f2e17"
PLAN = "8e1ee0409a5cf7e4c54edc709c68a0c2ec903ead269711d0721537582bce1a74"
SELECTION = "8440728663e107ae3247d993f2e20f682590b3aeac6a7c0ac601e075b483fa07"


def pinned(file, expected):
    source = file.read_bytes()
    if sha256(source).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {file.name}")
    return source


def extract_dark(folder, np, fits, bias, rows, expected_identity):
    raw = (folder / "acquisizione.json").read_bytes()
    receipt = json.loads(raw)
    if receipt["selectionSha256"] != SELECTION or len(receipt["records"]) != len(rows):
        raise ValueError("Unexpected dark receipt")
    maps = {}
    for selected, record in zip(rows, receipt["records"], strict=True):
        oid = selected["md5sum"]
        if record["archiveMd5"] != oid or record["file"] != oid + ".fits":
            raise ValueError("Unexpected dark exposure")
        filename = folder / record["file"]
        with filename.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != record["sha256"]:
                raise ValueError("Unexpected dark bytes")
        with fits.open(filename, memmap=False, disable_image_compression=True) as stored:
            if len(stored) != 2 or stored[1].verify_datasum() != 1:
                raise ValueError("Invalid dark DATASUM")
        with fits.open(filename, memmap=False) as image:
            primary, detector = image[0].header, image["S12"]
            if (primary["OBSTYPE"], primary["EXPTIME"], primary["FILTER"]) != ("dark", 300, selected["ifilter"]):
                raise ValueError("Unexpected dark metadata")
            if {key: detector.header[key] for key in bias["READOUT"]} != expected_identity:
                raise ValueError("Dark readout differs from v456")
            for amplifier in ("A", "B"):
                active = detector.data[bias["section"](detector.header["DATASEC" + amplifier])].astype(np.float32)
                overscan = detector.data[bias["section"](detector.header["BIASSEC" + amplifier])].astype(np.float32)
                if active.shape != (4096, 1024) or overscan.shape != (4096, 50):
                    raise ValueError("Dark geometry differs")
                signal = active - np.median(overscan, axis=1, keepdims=True)
                valid = np.isfinite(signal) & (active < 30000)
                usable = valid.reshape(256, 16, 64, 16).sum(axis=(1, 3)) >= 231
                tiles = np.where(valid, signal, np.nan).reshape(256, 16, 64, 16).transpose(0, 2, 1, 3)
                values = np.full((256, 64), np.nan)
                values[usable] = np.nanmedian(tiles[usable], axis=(1, 2))
                maps[amplifier, oid] = values
    return maps, sha256(raw).hexdigest()


def measure(np, all_darks, all_zeros, rows, selected):
    y = np.arange(256) * 16 + 8
    x = np.arange(128) * 16 + 8
    central = (y[:, None] >= 256) & (4096 - y[:, None] >= 256) & (x >= 256) & (2048 - x >= 256)
    results = {}
    labels = ("ascending", "descending")

    def center(maps, common):
        masked = maps[:, common]
        return masked - np.median(masked, axis=1, keepdims=True)

    for amplifier, columns in (("B", slice(0, 64)), ("A", slice(64, 128))):
        darks = np.stack([all_darks[amplifier, row["md5sum"]] for row in rows])
        zeros = np.stack([all_zeros[amplifier, row["md5sum"]] for row in selected])
        common = central[:, columns] & np.isfinite(darks).all(axis=0) & np.isfinite(zeros).all(axis=0)
        if common.sum() < 0.8 * 10752:
            raise ValueError("Insufficient common support")
        darks = center(darks, common)
        zeros = center(zeros, common)
        dark_mask = np.array([row["sequence"] == labels[0] for row in rows])
        zero_mask = np.array([row["sequence"] == labels[0] for row in selected])
        delta = np.median(zeros[~zero_mask], axis=0) - np.median(zeros[zero_mask], axis=0)
        results[amplifier] = {"centralBlocks": int(common.sum()), "biasDeltaRmsAdu": float(np.sqrt(np.mean(delta**2))),
                              "transfers": {}}
        for label, direction, train in ((labels[0], 1, dark_mask), (labels[1], -1, ~dark_mask)):
            baseline = np.median(darks[train], axis=0)
            target = darks[~train]
            tests = {"unchanged": baseline, "biasDelta": baseline + direction * delta,
                     "oppositeBiasDelta": baseline - direction * delta}
            values = {key: np.quantile(np.abs(target - prediction), 0.95, axis=1).tolist()
                      for key, prediction in tests.items()}
            results[amplifier]["transfers"][label] = {
                "testArchiveIds": [row["md5sum"] for row, training in zip(rows, train, strict=True) if not training],
                "p95AbsoluteResidualAdu": values,
                "improvedAgainstBoth": sum(right < fixed and right < opposite for fixed, right, opposite in zip(
                    values["unchanged"], values["biasDelta"], values["oppositeBiasDelta"], strict=True)),
            }
    return results, [label for label in labels if all(
        result["transfers"][label]["improvedAgainstBoth"] == 3 for result in results.values()
    )]


def main(args):
    pinned(ROOT / "PROTOCOLLO.md", PLAN)
    plan = json.loads(pinned(ROOT / "selezione.json", SELECTION))
    rows = plan["records"]
    expected = json.loads(pinned(PRIOR / "riscontro.json", BIAS_REPORT))["readout"]
    module = PRIOR / "misura.py"
    bias = {"__name__": "pinned_bias_analysis", "__file__": str(module)}
    exec(compile(pinned(module, BIAS_SCRIPT), str(module), "exec"), bias)
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    selected, zeros, identities, bias_receipt = bias["extract_bias"](args.zeros, np, fits)
    if any(identity != expected for identity in identities) or set(row["md5sum"] for row in selected) & set(
        row["md5sum"] for row in rows
    ):
        raise ValueError("Bias readout or disjointness differs")
    darks, dark_receipt = extract_dark(args.darks, np, fits, bias, rows, expected)
    values, passed = measure(np, darks, zeros, rows, selected)
    report = {"schema": "BKL046_S12_DARK_BIAS_HOLDOUT_V1", "protocolSha256": PLAN, "selectionSha256": SELECTION,
              "biasAcquisitionSha256": bias_receipt, "darkAcquisitionSha256": dark_receipt,
              "darkExposureSeconds": 300, "darkFrameCount": len(rows), "zeroFrameCount": len(selected),
              "publicSkyFramesInNight": plan["publicSkyFrames"], "sameReadoutAsV456": True,
              "directionsMeetingFrozenCriterion": passed, "results": values,
              "nativeExecutions": 0, "scientificClosure": False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("darks", "zeros", "output"):
        parser.add_argument(key, type=Path)
    main(parser.parse_args())
