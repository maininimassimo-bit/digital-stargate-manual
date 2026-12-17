"""Reconcile exported DrizzlePac CR masks with archived ACS DQ and guest counts."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(path, receipt):
    with path.open("rb") as stream:
        require(path.stat().st_size == receipt["bytes"] and
                file_digest(stream, "sha256").hexdigest() == receipt["sha256"], path)


def count(archive_dq, good_mask):
    require(archive_dq.shape == good_mask.shape and
            np.logical_or(good_mask == 0, good_mask == 1).all(), "Invalid CR mask")
    archived = (np.asarray(archive_dq, dtype=np.uint16) & 4096) != 0
    replayed = good_mask == 0
    return dict(archived=int(archived.sum()), replayed=int(replayed.sum()),
                overlap=int(np.count_nonzero(archived & replayed)))


def main(root, inputs):
    metadata = json.loads((root / "esito-guest.json").read_bytes())
    bindings = {row["name"]: row for row in json.loads((root / "associazioni.json").read_bytes())}
    params = json.loads((root / "parametri.json").read_bytes())
    visits = {}
    for visit, details in params["associations"].items():
        require(metadata["visits"].get(visit, {}).get("exit") == 0, visit)
        export = root / "export" / "result" / visit
        prefix = f"result/{visit}/"
        receipt = metadata["files"]
        report = export / "esito-replay.json"
        verify(report, receipt[prefix + report.name])
        replay = json.loads(report.read_bytes())["files"]
        require(set(replay) == set(details["inputFiles"]), visit)
        masks = {}
        for filename in details["inputFiles"]:
            archived = inputs / filename
            verify(archived, bindings[filename])
            require(replay[filename]["inputSha256"] == bindings[filename]["sha256"], filename)
            rootname = filename.removesuffix("_flc.fits")
            with fits.open(archived, memmap=False) as hdus:
                hdus.verify("exception")
                science = {h.header["CCDCHIP"]: h.ver for h in hdus if h.name == "SCI"}
                chips = {row["chip"]: row for row in replay[filename]["chips"]}
                require(set(science) == set(chips) == {1, 2}, filename)
                for chip, ext in sorted(science.items()):
                    mask = f"{rootname}_sci{ext}_crmask.fits"
                    path = export / mask
                    verify(path, receipt[prefix + mask])
                    with fits.open(path, memmap=False) as good:
                        good.verify("exception")
                        dq = hdus["DQ", ext].data
                        require(dq.shape == (2048, 4096) and len(good) == 1, mask)
                        row = count(dq, good[0].data)
                    require(all(value == chips[chip][key] for key, value in row.items()), mask)
                    masks[mask] = dict(row, exposure=filename, chip=chip, extver=ext)
        found = {path.name for path in export.glob("*_crmask.fits")}
        require(found == set(masks) and len(masks) == 10, visit)
        visits[visit] = masks
    return dict(visits=visits, archivedDqBit=4096, replayedBadMaskValue=0,
                historicalMaskBytesCompared=False, photometryQualified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = main(args.root, args.inputs)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
