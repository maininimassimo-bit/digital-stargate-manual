"""Check identifiability and compute held-dose response from paired camera summaries."""
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean
import sys

PLAN_SHA256 = "f4b5949e624a7b64a30591626b56449d0eda6da5babf8f3eebf513833c895c9c"
TV4_SHA256 = "bbbd2bd26a72fe65db87ef0a2a335a89ccaf3b06dd9236d4e70b3d2b089145a0"


def load(path):
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8-sig")), sha256(raw).hexdigest()


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def regression(points):
    x, y = zip(*points, strict=True)
    ax, ay = mean(x), mean(y)
    denominator = sum((v - ax) ** 2 for v in x)
    if denominator <= 0:
        raise ValueError("DEGENERATE_REGRESSION")
    slope = sum((u - ax) * (v - ay) for u, v in points) / denominator
    return ay - slope * ax, slope


def check_roster(plan, data):
    if data["schema"] != "BKL046_CAMERA_PAIRED_DOSE_SUMMARIES_V1":
        raise ValueError("INPUT_SCHEMA")
    items, settings = data["rows"], data["configurationSha256"]
    if len(settings) != 64 or any(letter not in "0123456789abcdef" for letter in settings):
        raise ValueError("CAMERA_CONFIGURATION")
    sessions = set()
    acquired = set()
    groups = defaultdict(list)
    for row in items:
        session, level, pair = row["session"], row["level"], row["pair"]
        if not session or type(pair) is not int or row["configurationSha256"] != settings:
            raise ValueError("PAIR_IDENTITY")
        sessions.add(session)
        ids = row["flatSha256"] + row["darkSha256"]
        if len(row["flatSha256"]) != 2 or len(row["darkSha256"]) != 2 or any(
            len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest) for digest in ids
        ) or len(set(ids)) != 4 or any(digest in acquired for digest in ids):
            raise ValueError("FRAME_REUSED_OR_UNPINNED")
        acquired.update(ids)
        if level not in plan["targetFractionsOfUsableSignal"]:
            raise ValueError("UNDECLARED_LEVEL")
        groups[session, level].append(row)
    if len(sessions) != plan["requiredIndependentSessions"]:
        raise ValueError("SESSION_ROSTER")
    for session in sessions:
        for level in plan["targetFractionsOfUsableSignal"]:
            rows = groups[session, level]
            if sorted(row["pair"] for row in rows) != list(range(plan["matchedPairsPerLevelPerSession"])):
                raise ValueError("LEVEL_PAIR_ROSTER")
    return items


def inspect_row(row, plan):
    dose = row["pairedMonitorDose"]
    light_time, dark_time = row["flatSeconds"], row["darkSeconds"]
    if len(light_time) != 2 or len(dark_time) != 2 or light_time != dark_time or not all(
        number(value) and value > 0 for value in light_time
    ):
        raise ValueError("DARK_TIME_MATCH")
    required = ("flatMeanDn", "darkMeanDn", "flatCenteredDifferenceVarianceDn2",
                "darkCenteredDifferenceVarianceDn2", "flatMeanDifferenceDn", "darkMeanDifferenceDn",
                "clippedFraction", "usableSignalSpanDn")
    if not all(number(row[name]) for name in required) or row["usableSignalSpanDn"] <= 0:
        raise ValueError("NONFINITE_MEASUREMENT")
    if not 0 <= row["clippedFraction"] <= 1 or min(row["flatCenteredDifferenceVarianceDn2"],
                                                   row["darkCenteredDifferenceVarianceDn2"]) < 0:
        raise ValueError("VARIANCE_OR_CLIPPING_DOMAIN")
    signal = row["flatMeanDn"] - row["darkMeanDn"]
    lo, hi = plan["analysisSignalSpanFractions"]
    eligible = row["clippedFraction"] == 0 and lo <= row["level"] <= hi and signal > 0
    if row["monitorSynchronized"] is not True or dose is None:
        status, integrated, mismatch = "UNMONITORED", None, None
    elif len(dose) != 2 or not all(number(value) and value > 0 for value in dose):
        raise ValueError("DOSE_RANGE")
    else:
        integrated = mean(dose)
        mismatch = abs(dose[1] - dose[0]) / integrated
        status = "ELIGIBLE" if eligible else "EXCLUDED_FIT_RANGE_OR_CLIPPING"
        if mismatch > plan["maxRelativeDoseDisagreementWithinFlatPair"]:
            status = "DOSE_PAIR_MISMATCH"
    return dict(session=row["session"], level=row["level"], pair=row["pair"], status=status, dose=integrated,
                flatSeconds=mean(light_time), signalDn=signal, clippedFraction=row["clippedFraction"],
                dosePairRelativeMismatch=mismatch, usableSignalSpanDn=row["usableSignalSpanDn"],
                flatTemporalVarianceDn2=row["flatCenteredDifferenceVarianceDn2"] / 2,
                darkTemporalVarianceDn2=row["darkCenteredDifferenceVarianceDn2"] / 2,
                flatMeanDifferenceDn=row["flatMeanDifferenceDn"], darkMeanDifferenceDn=row["darkMeanDifferenceDn"])


def response_fold(candidate, peers, field):
    points = [(row[field], row["signalDn"]) for row in peers]
    if len({x for x, _ in points}) < 3:
        return dict(status="INSUFFICIENT_DISTINCT_PREDICTOR_VALUES")
    intercept, slope = regression(points)
    residual = candidate["signalDn"] - (intercept + slope * candidate[field])
    return dict(status="EVALUATED", signedResidualDn=residual,
                residualFractionOfUsableSpan=residual / candidate["usableSignalSpanDn"])


def analyze(plan, data):
    rows = [inspect_row(row, plan) for row in check_roster(plan, data)]
    if not data["doseReferenceId"] or not data["doseReferenceUnit"]:
        return dict(status="INDEPENDENT_DOSE_UNAVAILABLE", rows=rows, responseFolds=[], temporalTransfer={})
    same = [row for row in rows if row["status"] == "ELIGIBLE"]
    sessions = sorted({row["session"] for row in rows})
    scope = {}
    for session in sessions:
        supported = {row["level"] for row in same if row["session"] == session}
        support = [row for row in same if row["session"] == session]
        if len(supported) < 4:
            continue
        _, slope = regression([(row["signalDn"], row["flatTemporalVarianceDn2"]) for row in support])
        scope[session] = dict(temporalVarianceSlopeDnPerElectronIfModelApplies=slope,
                              gainQualificationAccepted=False)
    folds = []
    for candidate in same:
        session, level = candidate["session"], candidate["level"]
        by_level = [peer for peer in same if peer["session"] == session and peer["level"] != level]
        by_session = [peer for peer in same if peer["session"] != session]
        folds.append(dict(session=session, heldLevel=level, pair=candidate["pair"],
                          withinSession=response_fold(candidate, by_level, "dose"),
                          acrossSessions=response_fold(candidate, by_session, "dose"),
                          timingOnlyControl=response_fold(candidate, by_level, "flatSeconds")))
    status = "DESCRIPTIVE_RESULTS" if len(scope) == len(sessions) else "INSUFFICIENT_MONITORED_LEVELS"
    return dict(status=status, rows=rows, responseFolds=folds, temporalTransfer=scope)


def main(source, output):
    plan, plan_pin = load(Path(__file__).with_name("protocollo.json"))
    if plan_pin != PLAN_SHA256:
        raise ValueError("PROTOCOL_PIN")
    data, input_pin = load(source)
    if data.get("schema") == "BKL046_TV4_ABBA_CENTER_DOSE_IDENTIFIABILITY_V1":
        if input_pin != TV4_SHA256 or data["independentDoseObserved"] or data["doseAndGainSeparable"]:
            raise ValueError("HISTORICAL_CONTROL_PIN")
        result = dict(status="INDEPENDENT_DOSE_UNAVAILABLE", historicalScene="TV4_CLEAR1",
                      fittedResponse=False, originalFitsPreviouslyVerified=data["fitsVerified"])
    else:
        result = analyze(plan, data)
    report = dict(schema="BKL046_QHY695A_DOSE_ANALYSIS_V1", protocolSha256=plan_pin,
                  inputSha256=input_pin, cameraQualified=False, nativeExecutions=0, scientificClosures=0, **result)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))