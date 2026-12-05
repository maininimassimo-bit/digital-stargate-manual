from argparse import ArgumentParser
from hashlib import file_digest, sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
RECEIPT_SHA = "40b17463ee792077fb1c140556a0ac4520f8e1b81a974b6f21cc779c51f87d22"
EXPECTED_VERSIONS = {"drizzlepac": "3.11.0", "tweakwcs": "0.8.12", "numpy": "2.4.2",
                     "astropy": "7.2.0", "stwcs": "1.7.7", "photutils": "2.3.0"}
ARCHIVE_DIRS = {"seed": "BKL046-F656N-HH24-M76-NGC6888-20261205",
                "extended": "BKL046-F656N-NGC6888-censimento-DQ-20261205",
                "stages": "BKL046-F656N-NGC6888-stadi-DQ-20261205"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify(path, expected, size=None):
    need(path.is_file() and (size is None or path.stat().st_size == size), f"Invalid size or file: {path.name}")
    need(checksum(path) == expected, f"SHA-256 differs: {path.name}")


def copy_checked(source, target, digest):
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src, dst, length=4 * 1024 * 1024)
    verify(target, digest, source.stat().st_size)


def read_inputs():
    raw = (HERE / "ingressi-replay-a.json").read_bytes()
    need(sha256(raw).hexdigest() == RECEIPT_SHA, "Input receipt differs")
    return json.loads(raw)


def source_location(name, layout, directory):
    if layout == "flat":
        return directory / name
    exposure, stage = name[:-5].split("_")
    pair = exposure in ("ifiv01leq", "ifiv02ifq")
    if stage == "flt":
        folder = directory.parent / ARCHIVE_DIRS["stages"] if pair else directory
        return folder / name
    folder = directory.parent / ARCHIVE_DIRS["seed" if pair else "extended"]
    return folder / f"{exposure}-flc.fits"


def compare(before_path, after_path, root, np, fits):
    by_chip = {}
    with fits.open(before_path, memmap=True) as original, fits.open(after_path, memmap=True) as result:
        for index, chip in ((1, 2), (2, 1)):
            a, b = [h["DQ", index].data for h in (original, result)]
            need(a.shape == b.shape == (2051, 4096), f"DQ geometry differs: {root}, UVIS{chip}")
            need(all(h["SCI", index].header["CCDCHIP"] == chip for h in (original, result)),
                 f"Chip differs: {root}, UVIS{chip}")
            need(all(original["SCI", index].header.get(key) == result["SCI", index].header.get(key)
                     for key in ("WCSNAME", "CRPIX1", "CRPIX2", "CRVAL1", "CRVAL2",
                                 "CD1_1", "CD1_2", "CD2_1", "CD2_2")),
                 f"Active WCS changed: {root}, UVIS{chip}")
            totals = dict.fromkeys(("both", "archivedOnly", "regeneratedOnly", "otherBitsChanged"), 0)
            for offset in range(0, a.shape[0], 128):
                original_dq = a[offset:offset+128].astype(np.uint16)
                new_dq = b[offset:offset+128].astype(np.uint16)
                prior, current = (original_dq & 4096) != 0, (new_dq & 4096) != 0
                masks = (prior & current, prior & ~current, current & ~prior,
                         ((original_dq ^ new_dq) & (0xFFFF ^ 4096)) != 0)
                for key, mask in zip(totals, masks, strict=True):
                    totals[key] += int(np.count_nonzero(mask))
            totals["pixels"] = a.size
            totals["bit4096Exact"] = totals["archivedOnly"] == totals["regeneratedOnly"] == 0
            by_chip[str(chip)] = totals
    return by_chip


def run(args, table, entries, work):
    need(sys.platform == "linux" and tuple(sys.version_info[:3]) == (3, 12, 13), "Wrong operating system or Python")
    for package, target in EXPECTED_VERSIONS.items():
        need(version(package) == target, f"Runtime differs: {package}")
    from astropy.io import fits
    from drizzlepac import astrodrizzle
    import numpy as np

    work.mkdir()
    iref = work / "iref"
    iref.mkdir()
    copy_checked(table, iref / table.name, args.table["sha256"])
    for name, spec in entries.items():
        copy_checked(spec["path"], work / name, spec["sha256"])
    os.chdir(work)
    os.environ["iref"] = str(iref) + "/"
    prefix = f"{args.visit}-{args.stage}-replay"
    astrodrizzle.AstroDrizzle(input=list(entries), output=prefix, mdriztab=True,
                            resetbits=4096, crbit=4096, updatewcs=False, in_memory=False,
                            num_cores=1, proc_unit="native", stepsize=10,
                            preserve=False, clean=False, runfile=prefix)
    logfile = work / (prefix + ".log")
    need(logfile.is_file() and "AstroDrizzle parameters read from row 42." in logfile.read_text(encoding="utf-8"),
         "Expected MDRIZTAB row missing in log")
    comparison = {}
    for name, spec in entries.items():
        result = work / name
        comparison[name] = {"inputSha256": spec["sha256"], "outputSha256": checksum(result),
                            "chips": compare(spec["path"], result, name, np, fits)}
        verify(spec["path"], spec["sha256"], spec["bytes"])
    return {"files": comparison, "astrometrySource": "archived active WCS; pre-drizzle WCS identity unproved",
            "logSha256": checksum(logfile), "scientificClosure": False}


def main():
    parser = ArgumentParser()
    parser.add_argument("visit", choices=("ifiv01040", "ifiv02020"))
    parser.add_argument("stage", choices=("flt", "flc"))
    parser.add_argument("sources", type=Path)
    parser.add_argument("--layout", choices=("flat", "archive"), required=True)
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    receipt = read_inputs()
    args.table = receipt["mdriztab"]
    table = HERE / args.table["filename"]
    verify(table, args.table["sha256"])
    entries = {}
    for exposure, stages in receipt["archiveInputs"][args.visit].items():
        name = f"{exposure}_{args.stage}.fits"
        spec = dict(stages[args.stage])
        spec["path"] = source_location(name, args.layout, args.sources.resolve(strict=True))
        verify(spec["path"], spec["sha256"], spec["bytes"])
        entries[name] = spec
    report = {"visit": args.visit, "stage": args.stage, "inputHashReceipt": RECEIPT_SHA,
              "inputsVerified": len(entries), "executed": bool(args.work)}
    if args.work:
        work = args.work.resolve(strict=True) / f"{args.visit}-{args.stage}"
        report.update(run(args, table, entries, work))
        with (work / "esito-replay.json").open("x", encoding="utf-8", newline="\n") as out:
            print(json.dumps(report, indent=2, sort_keys=True), file=out)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
