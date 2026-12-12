import json
from hashlib import file_digest, sha256
from pathlib import Path
import statistics
import sys


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def summarize(report, replica, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    original_hash = digest(report)
    if original_hash != digest(replica):
        raise ValueError("Replica differs from first run")
    raw = json.loads(report.read_bytes())
    if raw["protocolSha256"] != sha256(protocol.read_bytes()).hexdigest():
        raise ValueError("Report protocol differs")
    rows = []
    for short in raw["files"]:
        if short["seconds"] != 10:
            continue
        matched = [long for long in raw["files"] if long["visit"] == short["visit"]
                   and long["chip"] == short["chip"] and long["seconds"] == 340]
        if len(matched) != 3:
            raise ValueError("Frozen cohort lost a long exposure")
        for clip in ("4", "6"):
            eligible = short["outcomes"][clip]["tiles"]
            selected = sorted(eligible, key=lambda x: x["robustScatter"])[:len(eligible)//2]
            for long in matched:
                indexed = {tuple(x["origin"]): x for x in long["outcomes"][clip]["tiles"]}
                pairs = [(spot, indexed[tuple(spot["origin"])]) for spot in selected
                         if tuple(spot["origin"]) in indexed]
                if len(pairs) < 20:
                    raise ValueError("Too few paired detector locations")

                def stats(label):
                    key = "apertureVarianceRatio"
                    a = [s[label][key] for s, _ in pairs]
                    b = [l[label][key] for _, l in pairs]
                    lags = {lag: statistics.median(l[label]["lags"][lag][1] - s[label]["lags"][lag][1]
                                                     for s, l in pairs)
                            for lag in pairs[0][0][label]["lags"]}
                    return dict(shortMedian=statistics.median(a), longMedian=statistics.median(b),
                                pairedMedianDifference=statistics.median(y - x for x, y in zip(a, b, strict=True)),
                                pairedMedianLagDifference=lags)

                rows.append(dict(short=short["file"], long=long["file"], visit=short["visit"],
                                 chip=short["chip"], clip=int(clip), locations=len(pairs),
                                 sameNominalPointing=long["file"] in spec["samePointingLong"],
                                 observed=stats("observed"), iid=stats("iid")))
    if len(rows) != 24:
        raise ValueError("Pair count differs")
    payload = dict(schema="BKL046_GO9433_ACS_FLT_ERR_COVARIANCE_SUMMARY_V1", fullReportSha256=original_hash,
                   protocolSha256=raw["protocolSha256"], byteIdenticalReplica=True, comparisons=rows,
                   executedPixInsight=False, scientificClosures=0)
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    summarize(*(Path(x) for x in sys.argv[1:]))
