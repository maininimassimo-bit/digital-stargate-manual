"""Check actual hst1pass outputs and distinguish an early STOP from photometry."""
import hashlib
import json
import math
from pathlib import Path
import sys

V672_SHA = "6fbb154a316bc20a04e0ead419afd56483bb0bf868b057e6927e3182111d5142"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return data


def catalog(raw):
    rows = []
    for line in raw.decode("ascii").splitlines():
        if line.strip() and not line.startswith("#"):
            fields = [float(v) for v in line.split()]
            if len(fields) != 7 or not all(math.isfinite(v) for v in fields):
                raise ValueError("Malformed hst1pass row")
            rows.append(fields)
    if not rows:
        raise ValueError("No pipeline catalogue rows")
    return rows


def match(rows, x, y):
    candidates = [(math.hypot(row[0]-x, row[1]-y), row) for row in rows
                  if abs(row[0]-x) <= 1 and abs(row[1]-y) <= 1]
    matches = [(d,row) for d,row in candidates if d <= 1]
    if len(matches) != 1:
        return dict(matchesWithinPixel=len(matches))
    distance, (_,_,m,M,q,s,S) = matches[0]
    return dict(matchesWithinPixel=1, separationPx=distance, m=m, M=M, q=q,
                sky=s, tableSky=S, tableCorrectionMag=m-M)


def main(root, work):
    pins = json.loads((work/"ingressi.json").read_text(encoding="utf-8"))
    case_report = []
    tables = {}
    dataset = {"F502N":"ibch01tvq","F656N":"ibch01ttq","F673N":"ibch01u9q"}
    baseline = root/"BKL046-SPCC-WFC3-conteggi-v667"
    repeats = root/"BKL046-SPCC-NGC1850-ripetizioni-v672"
    for case, row in pins["files"].items():
        checked(work/row["psf"],row["psfSha"])
        log = checked(work/row["log"],row["logSha"]).decode("ascii")
        stopped = "USER-DEFINED SUBARRAYS" in log and "ISSUBARRAY:  T" in log
        n = 0
        if case in dataset:
            if row["image"] != dataset[case]+"_flt.fits" or not stopped or row["table"] is not None:
                raise ValueError("Unexpected subarray status")
            checked(baseline/row["image"],row["imageSha"])
        else:
            if stopped or row["table"] is None or "NLISTs:" not in log:
                raise ValueError("Positive control did not reach catalogue")
            source = (root/"BKL046-SPCC-NGC1850-coppie-cte-v673" if case=="FLT" else repeats)
            checked(source/row["image"].replace("_","-"),row["imageSha"])
            rows = catalog(checked(work/row["table"],row["tableSha"]))
            n = len(rows)
            tables[case]=rows
        case_report.append(dict(case=case, image=row["image"], model=row["psf"],
                                exitCode=row["exitCode"], userSubarrayRejected=stopped,
                                catalogRows=n, fpExceptionsReported="floating-point exceptions" in log))
    prior = json.loads(checked(repeats/"riscontro.json",V672_SHA))
    reference = next(x for x in prior["repeatedF656N"] if x["dataset"] == "icza01bbq")
    matches = []
    for star in reference["records"]:
        chip, = star["chips"]
        if chip["chip"] != 2:
            raise ValueError("Unexpected reference chip")
        matches.append(dict(sourceId=star["sourceId"], fitsXY=[chip["x"]+1,chip["y"]+1],
                            results={name:match(rows,chip["x"]+1,chip["y"]+1)
                                     for name,rows in tables.items()}))
    print(json.dumps(dict(schema="BKL046-NGC1850-hst1pass-execution-v676",
                          cases=case_report, fullFrameReferenceMatches=matches,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
