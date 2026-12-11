"""Compare PS1 catalog contrasts and ZTF fits at the same observed pairs."""
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys

PLAN_SHA = "e4fdd97289b33b4b314654b5d29aca0c872b872d7e0d0ac234e7141635401bc8"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return json.loads(raw.decode("utf-8-sig"))


def zero_points(source, targets, minimum):
    offsets = {}
    for pair in source["pairs"]:
        for side, ref in zip(("first", "second"), pair["visits"], strict=True):
            if ref in offsets or (set(pair["measurements"]) & targets):
                raise ValueError("FOOTPRINT_REFERENCE_NOT_DISJOINT")
            data = [star["ps1r"] - star[side]["empirical"] for star in pair["measurements"].values()]
            if len(data) < minimum:
                offsets[ref] = dict(status="INSUFFICIENT_CALIBRATORS", controls=len(data))
                continue
            center = median(data)
            offsets[ref] = dict(status="VERIFIED_CONTROL_OFFSET", controls=len(data), offset=center,
                                mad=median(abs(value - center) for value in data))
    return offsets


def total(faint, bright):
    return -2.5 * math.log10(10 ** (-0.4 * faint) + 10 ** (-0.4 * bright))


def compare(source, offsets):
    rows = []
    for visit, fits in source["fits"].items():
        zero = offsets[visit]
        for pair, fit in zip(source["candidates"], fits, strict=True):
            row = dict(visit=visit, faint=pair["faint"], bright=pair["bright"], separation=pair["separation"],
                       isolated=pair["strictIsolated"], fitStatus=fit["status"], controlStatus=zero["status"])
            if fit["status"] != "OK" or zero["status"] != "VERIFIED_CONTROL_OFFSET":
                rows.append(dict(row, status="NOT_COMPARABLE"))
                continue
            faint, bright = pair["magnitudes"]
            one, two, companion = [fit[name] for name in ("faintSingleMag", "faintJointMag", "brightJointMag")]
            if None in (one, two, companion):
                rows.append(dict(row, status="NONPOSITIVE_FLUX"))
                continue
            offset = zero["offset"]
            row.update(status="COMPARED", rawFaintSingle=one - faint, rawFaintJoint=two - faint,
                       adjustedFaintSingle=one + offset - faint, adjustedFaintJoint=two + offset - faint,
                       jointContrast=(two - companion) - (faint - bright),
                       adjustedJointTotal=total(two, companion) + offset - total(faint, bright))
            rows.append(row)
    return rows


def summarize(rows, bins):
    metrics = ["rawFaintSingle", "rawFaintJoint", "adjustedFaintSingle", "adjustedFaintJoint",
               "jointContrast", "adjustedJointTotal"]
    output = []
    for isolated_only in (False, True):
        for index, (lower, upper) in enumerate(bins):
            grouped = defaultdict(list)
            for row in rows:
                in_bin = lower <= row["separation"] < upper or (index == len(bins) - 1 and row["separation"] == upper)
                if in_bin and (not isolated_only or row["isolated"]):
                    grouped[row["faint"], row["bright"]].append(row)
            result = []
            for identities, group in sorted(grouped.items()):
                eligible = [row for row in group if row["status"] == "COMPARED"]
                if not eligible:
                    continue
                results = {metric: median(abs(row[metric]) for row in eligible) for metric in metrics}
                signed = {metric: median(row[metric] for row in eligible) for metric in metrics}
                result.append(dict(faint=identities[0], bright=identities[1], comparedVisits=len(eligible),
                                   medianAbsolute=results, medianSigned=signed))
            aggregation = {metric: median(pair["medianAbsolute"][metric] for pair in result)
                           for metric in metrics} if result else {}
            output.append(dict(boundsArcsec=[lower, upper], isolatedOnly=isolated_only, plannedPairs=len(grouped),
                               comparedPairs=len(result), comparisons=sum(pair["comparedVisits"] for pair in result),
                               mediansOfAbsolutePairMedians=aggregation,
                               calibratedFaintJointBetterPairs=sum(
                                   row["medianAbsolute"]["adjustedFaintJoint"] < row["medianAbsolute"]["adjustedFaintSingle"]
                                   for row in result), pairs=result))
    return output


def main(crowded, isolated, output):
    policy = checked(Path(__file__).with_name("protocollo.json"), PLAN_SHA)
    source = checked(crowded, policy["observedPairsSha256"])
    calibrators = checked(isolated, policy["isolatedPhotometrySha256"])
    targets = {row[key] for row in source["candidates"] for key in ("faint", "bright")}
    assert len(targets) == 58
    zeros = zero_points(calibrators, targets, policy["minimumIndependentZeroPointStarsPerVisit"])
    assert set(zeros) == set(source["fits"])
    rows = compare(source, zeros)
    assert len(rows) == 290
    report = dict(schema="BKL046_ZTF_M20_PAIR_PS1_CONTRAST_RESULT_V1", protocolSha256=PLAN_SHA,
                  zeroPoints=zeros, observations=rows, summary=summarize(rows, policy["separationBinsArcsec"]),
                  sourceAbsoluteFluxQualified=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))