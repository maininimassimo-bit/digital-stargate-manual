"""Replay the frozen IC1805 oracle-mask test and evaluate a lower support floor."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys


SOURCE_PIN = "b3dbaf2e38d9996fb312c624ae88a9efef69cef7d1bb28146dfeafabf6e76e73"
ARCHIVE_PIN = "4a8fab6441bbdbc5a2f1a6e96fb5e8abc8c231adb8fe1fffdc64faa6c0c54373"


def verify_inputs(bank):
    source = bank / "analizza.py"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_PIN:
        raise ValueError("Frozen analyzer differs")
    archive = bank / "BKL046-IC1805-fondo-supporto-maschera-v1.zip"
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE_PIN:
        raise ValueError("Frozen archive differs")
    from zipfile import ZipFile
    with ZipFile(archive) as package:
        if package.read("analizza.py") != raw or package.read("setup-inversione.py") != (bank / "setup-inversione.py").read_bytes():
            raise ValueError("Frozen analyzers differ from archived copies")
        previous = package.read("riscontro.json")
    return raw.decode("utf-8-sig"), previous


def run(text, bank, previous, dlls, root, minimum):
    anchor = "MINIMUM=12"
    if text.count(anchor) != 1:
        raise ValueError("Min support declaration differs")
    changed = text.replace(anchor, f"MINIMUM={minimum}")
    folder = root / str(minimum)
    folder.mkdir()
    output = folder / "riscontro.json"
    prior_argv = sys.argv
    try:
        sys.argv = [str(x) for x in (bank/"analizza.py", folder, previous, bank/"setup-inversione.py", dlls, output)]
        with redirect_stdout(StringIO()):
            exec(compile(changed, str(bank/"analizza.py"), "exec"), {"__name__": "__main__"})
    finally:
        sys.argv = prior_argv
    return output.read_bytes()


def analyze(baseline, changed):
    before = json.loads(baseline)
    after = json.loads(changed)
    if len(before["trials"]) != len(after["trials"]) or len(after["trials"]) != 1512:
        raise ValueError("Unexpected trial roster")
    newly_scored = []
    for original, row in zip(before["trials"], after["trials"]):
        key = ("reference", "target", "profile", "fraction")
        if any(original[field] != row[field] for field in key):
            raise ValueError("Unpaired trial")
        if original["state"] == "EVALUABLE":
            if row != original:
                raise ValueError("Original accepted trial changed")
        elif row["state"] == "EVALUABLE":
            newly_scored.append(row)
    scenarios = {(row["profile"], row["fraction"]) for row in newly_scored}
    if scenarios != {("broadCorner", 0.05)} or len(newly_scored) != 72:
        raise ValueError("Unexpected additional test domain")
    geometry = next(r for r in after["masks"] if r["profile"] == "broadCorner" and r["peakFraction"] == .05)
    methods = {}
    for method in ("offset", "plane"):
        directions = [row[label]["models"][method] for row in newly_scored for label in ("forward", "reverse")]
        methods[method] = {
            "passesBothDirections": sum(all(row[label]["models"][method]["within5Percent"]
                                            for label in ("forward", "reverse")) for row in newly_scored),
            "maxAbsoluteRelativeFluxError": max(abs(r["relativeFluxError"]) for r in directions),
            "medianAbsoluteRelativeFluxError": median(abs(r["relativeFluxError"]) for r in directions),
            "maxRelativeL2": max(r["relativeL2"] for r in directions),
            "medianRelativeL2": median(r["relativeL2"] for r in directions),
        }
    return {
        "schema": "BKL046_IC1805_DIFFUSE_ORACLE_SUPPORT_FLOOR_SENSITIVITY_V1",
        "baselineArchiveSha256": ARCHIVE_PIN, "baselineExactReplay": True,
        "baselineMinimumCellsPerFold": 12, "diagnosticMinimumCellsPerFold": 6,
        "additionalCaseCount": len(newly_scored), "additionalGeometry": geometry,
        "methods": methods, "nativeExecutions": 0, "scientificClosures": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("bank", "previous", "dlls", "work", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    source, pinned = verify_inputs(args.bank)
    args.work.mkdir()
    baseline = run(source, args.bank, args.previous, args.dlls, args.work, 12)
    if baseline != pinned:
        raise ValueError("Original support protocol did not reproduce")
    changed = run(source, args.bank, args.previous, args.dlls, args.work, 6)
    result = analyze(baseline, changed)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
