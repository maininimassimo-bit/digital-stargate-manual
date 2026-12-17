"""Measure repeatability on stars closing all three pairwise DECam matches."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "BKL046-DECam-S12-Bias-Fotometria-Cielo-20261210"
SCRIPT = "a25440e55d18fdf56d7d2e2062488c9f232f8b6f77a261f4407ee123f17dfe7b"
PROTOCOL = "184c7eed3d6fe1c092fcdccf7a59d002254396804fc6cc3db656ec7ed69ba415"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def complete(np, frames, match):
    coords, fluxes = zip(*frames, strict=True)
    links = []
    sizes = []
    for first, second in ((0, 1), (0, 2), (1, 2)):
        left, right, _ = match(np, coords[first], coords[second])
        links.append(dict(zip(left.tolist(), right.tolist(), strict=True)))
        sizes.append(len(left))
    all_rows = [(i, j, links[1][i]) for i, j in links[0].items()
                if i in links[1] and links[2].get(j) == links[1][i]]
    if len(all_rows) < 12:
        raise ValueError("Too few cycle-consistent sources")
    ids = np.asarray(all_rows)
    rows = np.stack([flux[ids[:, col]] for col, flux in enumerate(fluxes)], axis=1)
    if not np.isfinite(rows).all() or (rows <= 0).any():
        raise ValueError("Invalid photometric sample")
    return coords[0][ids[:, 0]], rows, sizes


def spread(np, rows):
    reference = rows[:, :, 0]
    scales = np.median(reference / reference[:, [0]], axis=0)
    return np.expm1(np.ptp(np.log(rows / scales[None, :, None]), axis=1))


def evaluate(np, positions, rows, models):
    measured = spread(np, rows)
    top = np.quantile(measured, .95, axis=0)
    jackknife = []
    blocks = positions[:, 0] // 512
    for block in np.unique(blocks):
        subset = rows[blocks != block]
        if len(subset) >= 12:
            values = np.quantile(spread(np, subset), .95, axis=0)
            jackknife.append(values[1:] - values[0])
    delta = measured[:, 1:] - measured[:, [0]]
    return {"sources": len(rows), "medianSpread": dict(zip(models, np.median(measured, axis=0).tolist(), strict=True)),
            "p95Spread": dict(zip(models, top.tolist(), strict=True)),
            "maps": {model: {"p95Change": float(top[i+1]-top[0]),
                             "improvedStars": int(np.count_nonzero(delta[:, i] < 0)),
                             "worsenedStars": int(np.count_nonzero(delta[:, i] > 0)),
                             "leaveOneBlockOutP95ChangeRange": (
                                 [float(np.min(np.asarray(jackknife)[:, i])),
                                  float(np.max(np.asarray(jackknife)[:, i]))] if jackknife else None)}
                     for i, model in enumerate(models[1:])},
            "leaveOneBlockOutReplicates": len(jackknife)}


def main(sky, zeros, output):
    if digest(HERE / "PROTOCOLLO.md") != PROTOCOL or digest(PREVIOUS / "misura.py") != SCRIPT:
        raise ValueError("Frozen protocol or photometry changed")
    old = runpy.run_path(str(PREVIOUS / "misura.py"))
    bias_dir = old["PRIOR"]
    expected = json.loads(old["pinned"](bias_dir / "riscontro.json", old["BIAS_REPORT"]))["readout"]
    bias_source = old["pinned"](bias_dir / "misura.py", old["BIAS_SCRIPT"])
    bias = {"__name__": "pinned_bias", "__file__": str(bias_dir / "misura.py")}
    exec(compile(bias_source, bias["__file__"], "exec"), bias)
    selection = json.loads(old["pinned"](PREVIOUS / "selezione.json", old["SELECTION"]))["records"]
    sky_receipt = (sky / "acquisizione.json").read_bytes()
    receipt = json.loads(sky_receipt)
    if (receipt["selectionSha256"] != old["SELECTION"] or len(receipt["records"]) != len(selection)
            or sky_receipt != (PREVIOUS / "acquisizione.json").read_bytes()):
        raise ValueError("Sky receipt differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits

    zero_rows, planes, identities, bias_receipt = bias["extract_bias"](zeros, np, fits)
    if len(zero_rows) != 8 or any(readout != expected for readout in identities):
        raise ValueError("Zero calibration scope differs")
    output_rows = {}
    for amp in ("A", "B"):
        correction = old["bias_maps"](np, zero_rows, planes, amp)
        frames = {}
        for row, record in zip(selection, receipt["records"], strict=True):
            oid = row["md5sum"]
            file = sky / (oid + ".fits")
            if record["file"] != file.name or record["archiveMd5"] != oid or digest(file) != record["sha256"]:
                raise ValueError("Sky file differs")
            with fits.open(file, memmap=False, disable_image_compression=True) as stored:
                if len(stored) != 2 or stored[1].verify_datasum() != 1:
                    raise ValueError("Sky DATASUM differs")
            with fits.open(file, memmap=False) as image:
                header, detector = image[0].header, image["S12"]
                if ((header["OBSTYPE"], header["EXPTIME"], header["FILTER"]) != ("object", row["exposure"], row["ifilter"])
                        or {key: detector.header[key] for key in bias["READOUT"]} != expected):
                    raise ValueError("Sky readout differs")
                frames[oid] = old["measure_frame"](np, detector, amp, bias["section"], correction)
        for group in ("before", "after"):
            ids = [row["md5sum"] for row in selection if row["sequence"] == group]
            pos, rows, matched = complete(np, [frames[oid] for oid in ids], old["match"])
            bright = np.median(rows[:, :, 0], axis=1) > 10000
            subsets = {"all": np.full(len(rows), True), "2000_to_10000": ~bright, "above_10000": bright}
            output_rows[f"{amp}-{group}"] = {"pairwiseMatches": matched, "completeTriplets": len(rows),
                                            "apertureResults": {name: evaluate(np, pos[mask], rows[mask], old["MODELS"])
                                                                if int(mask.sum()) >= 12 else {"sources": int(mask.sum())}
                                                                for name, mask in subsets.items()}}
    result = {"schema": "BKL046_DECAM_S12_BIAS_SKY_COMPLETE_TRIPLETS_V1", "protocolSha256": PROTOCOL,
              "skyAcquisitionSha256": sha256(sky_receipt).hexdigest(), "biasAcquisitionSha256": bias_receipt,
              "results": output_rows, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "zeros", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    main(args.sky, args.zeros, args.output)
