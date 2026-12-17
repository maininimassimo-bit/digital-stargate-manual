"""Verify the stored IBE responses and the completeness of recovered FITS pairs."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

ROOT = Path(__file__).parent
VISITS = ("20180904517975", "20181125305405", "20181228317211", "20190107228704")
EXPECTED = {
    "all": VISITS, "control": VISITS, "margin-control": VISITS,
    "pair-a": (VISITS[1], VISITS[3]), "margin-pair-a": (),
    "pair-b": VISITS, "margin-pair-b": VISITS,
}


def read(name, digest, size):
    raw = (ROOT / name).read_bytes()
    if len(raw) != size or sha256(raw).hexdigest() != digest:
        raise ValueError(f"Evidence differs: {name}")
    return raw


def main():
    report = []
    for group in ("footprints", "margins"):
        archived = json.loads((ROOT / (group + ".json")).read_bytes())
        for r in archived["responses"]:
            rows = list(csv.DictReader(io.StringIO(read(r["name"] + ".txt", r["sha256"], r["size"]).decode())))
            if any((row["field"], row["ccdid"], row["qid"], row["filtercode"]) != ("408", "8", "1", "zr")
                   for row in rows):
                raise ValueError("Unexpected archive geometry")
            visits = tuple(sorted(row["filefracday"] for row in rows))
            if r["status"] != 200 or visits != EXPECTED[r["name"]]:
                raise ValueError("Coverage receipt differs")
            report.append(dict(test=r["name"], visits=visits, status=r["status"], sha256=r["sha256"]))
    cutouts = json.loads((ROOT / "cutouts.json").read_bytes())
    expected = {(key, visit, product) for key in ("pair-a", "pair-b") for visit in EXPECTED[key]
                for product in ("sciimg", "mskimg")}
    observed = {(row["point"], row["visit"], row["product"]) for row in cutouts}
    if observed != expected or len(cutouts) != len(expected):
        raise ValueError("Download attempt roster differs")
    recovered = set()
    for row in cutouts:
        for attempt in row["trials"]:
            if "file" in attempt:
                raw = read(attempt["file"], attempt["sha256"], attempt["bytes"])
                if not raw.startswith(b"SIMPLE  =") or len(raw) % 2880:
                    raise ValueError("FITS signature differs")
                recovered.add((row["point"], row["visit"], row["product"]))
    complete = sorted((p, v) for p, v, k in recovered if k == "sciimg" and (p, v, "mskimg") in recovered)
    record = dict(schema="BKL046_ZTF_ORION_ARCHIVE_FOOTPRINT_V1", footprintChecks=report,
                  downloadAttempts=len(expected), fitsAcquired=len(recovered), completeScienceMaskPairs=complete,
                  fitsHeadersQualified=False, fitExecuted=False, nativeExecutions=0)
    print(json.dumps(record, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
