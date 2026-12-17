"""Exercise identifiability and the held acquisition design with synthetic summaries."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import verifica

ROOT = Path(__file__).parent


def hashed(value):
    return sha256(value.encode()).hexdigest()


def fixture(plan, kind):
    config = hashed("synthetic-fixed-camera-config")
    rows = []
    for ii in range(plan["requiredIndependentSessions"]):
        session = f"synthetic-session-{ii}"
        for index, level in enumerate(plan["targetFractionsOfUsableSignal"]):
            for pair in range(plan["matchedPairsPerLevelPerSession"]):
                token = f"{session}:{index}:{pair}"
                duration = 10 * level
                dose = duration * (1 + 0.06 * ((index + 2 * ii) % 4))
                signal = 5000 * dose
                if kind == "curved":
                    signal += 270 * dose * dose
                rows.append(dict(session=session, level=level, pair=pair, configurationSha256=config,
                                 flatSha256=[hashed(token + ":flat:" + str(n)) for n in (0, 1)],
                                 darkSha256=[hashed(token + ":dark:" + str(n)) for n in (0, 1)],
                                 pairedMonitorDose=[dose, dose], monitorSynchronized=True,
                                 flatSeconds=[duration, duration], darkSeconds=[duration, duration],
                                 flatMeanDn=80 + signal, darkMeanDn=80, usableSignalSpanDn=54000,
                                 flatCenteredDifferenceVarianceDn2=2 * (16 + 0.42 * signal),
                                 darkCenteredDifferenceVarianceDn2=32, flatMeanDifferenceDn=0.0,
                                 darkMeanDifferenceDn=0.0, clippedFraction=0.0))
    return dict(schema="BKL046_CAMERA_PAIRED_DOSE_SUMMARIES_V1", configurationSha256=config, rows=rows,
                doseReferenceId="synthetic-photodiode", doseReferenceUnit="arb")


def maximum(result, scope):
    return max(abs(fold[scope]["signedResidualDn"]) for fold in result["responseFolds"]
               if fold[scope]["status"] == "EVALUATED")


def tests(output):
    plan, pin = verifica.load(ROOT / "protocollo.json")
    assert pin == verifica.PLAN_SHA256
    observations = fixture(plan, "linear")
    proper = verifica.analyze(plan, observations)
    assert proper["status"] == "DESCRIPTIVE_RESULTS" and len(proper["responseFolds"]) == 42
    assert maximum(proper, "withinSession") < 1e-8 and maximum(proper, "acrossSessions") < 1e-8
    assert maximum(proper, "timingOnlyControl") > 1000
    assert all(abs(row["temporalVarianceSlopeDnPerElectronIfModelApplies"] - 0.42) < 1e-10
               for row in proper["temporalTransfer"].values())

    curve = verifica.analyze(plan, fixture(plan, "curved"))
    assert maximum(curve, "withinSession") > 1000
    unmonitored = deepcopy(observations)
    unmonitored["doseReferenceId"] = None
    for row in unmonitored["rows"]:
        row["pairedMonitorDose"], row["monitorSynchronized"] = None, False
    result = verifica.analyze(plan, unmonitored)
    assert result["status"] == "INDEPENDENT_DOSE_UNAVAILABLE" and not result["responseFolds"]

    altered = deepcopy(observations)
    altered["rows"][0]["clippedFraction"] = 0.1
    altered["rows"][1]["pairedMonitorDose"][1] *= 1.05
    excluded = verifica.analyze(plan, altered)
    assert excluded["rows"][0]["status"] == "EXCLUDED_FIT_RANGE_OR_CLIPPING"
    assert excluded["rows"][1]["status"] == "DOSE_PAIR_MISMATCH"
    assert len(excluded["responseFolds"]) == 40
    duplicated = deepcopy(observations)
    duplicated["rows"][1]["flatSha256"] = duplicated["rows"][0]["flatSha256"]
    try:
        verifica.analyze(plan, duplicated)
    except ValueError as exc:
        assert str(exc) == "FRAME_REUSED_OR_UNPINNED"
    else:
        raise AssertionError("Reused frame was accepted")

    report = dict(schema="BKL046_QHY695A_DOSE_OFFLINE_TEST_V1", synthetic=True, actualCameraConnected=False,
                  measuredDoseRecoveredLinearFixture=True, measuredDoseDetectedCurvature=True,
                  timingDriftResidualMaxDn=maximum(proper, "timingOnlyControl"),
                  curvedResidualMaxDn=maximum(curve, "withinSession"), unmonitoredRefused=True,
                  clippedAndDoseMismatchExcluded=True, duplicateExposureRefused=True,
                  protocolSha256=pin, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    tests(Path(sys.argv[1]))