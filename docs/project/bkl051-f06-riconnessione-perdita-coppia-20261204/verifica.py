"""Design a seven-pair reconnect witness and certify numerical rank under clock bounds."""
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np

source = root / "BKL051-F06-riconnessione-ingresso-laboratorio-20261204" / "variante-336-solo-laboratorio.json"
pin = "8da76abb38cb065fcc4a4f1438ed09c2484b44614e271a4064a409b03fd320a6"
payload = source.read_bytes()
if sha256(payload).hexdigest() != pin:
    raise ValueError("F06_BASELINE_DESIGN_PIN")
previous = json.loads(payload)

def design_matrix(plan, left_and_right, pause_difference):
    time = np.asarray(left_and_right, float)
    gap = np.asarray(pause_difference, float)
    if time.shape != (len(plan), 2) or gap.shape != (len(plan),):
        raise ValueError("F06_TIMING_SHAPE")
    if not np.all(np.isfinite(time)) or not np.all(np.isfinite(gap)):
        raise ValueError("F06_NONFINITE_TIMING")
    if np.any(time[:, 1] <= time[:, 0]) or np.any(time[1:, 0] <= time[:-1, 1]):
        raise ValueError("F06_TIMING_ORDER")
    if np.max(np.abs(time)) > 1:
        raise ValueError("F06_TIMING_OUTSIDE_NORMALIZED_SESSION")
    group = np.array([d == "D1" for d, _ in plan])
    arm = np.array([direction for _, direction in plan], float)
    return np.column_stack((group, ~group, arm * np.diff(time, axis=1)[:, 0],
                            arm * np.diff(time*time, axis=1)[:, 0], gap))

def certify(matrix, time, time_error, pause_difference_error, *, deletion=True):
    time = np.asarray(time, float)
    if not np.isfinite(time_error) or not np.isfinite(pause_difference_error) or min(time_error, pause_difference_error) < 0:
        raise ValueError("F06_INVALID_TIMING_UNCERTAINTY")
    if 2*time_error >= min(np.min(np.diff(time, axis=1)), np.min(time[1:, 0] - time[:-1, 1])):
        raise ValueError("F06_UNCERTAIN_TIMING_ORDER")
    errs = np.zeros_like(matrix)
    errs[:, 2] = 2 * time_error
    errs[:, 3] = 2 * np.abs(time).sum(axis=1) * time_error + 2 * time_error*time_error
    errs[:, 4] = pause_difference_error
    groups = [("complete", np.arange(len(matrix)))]
    if deletion:
        groups.extend((f"omit-{i+1}", np.delete(np.arange(len(matrix)), i)) for i in range(len(matrix)))
    reports = []
    for label, ix in groups:
        a, e = matrix[ix], errs[ix]
        scale = np.linalg.norm(a, axis=0)
        if len(a) < a.shape[1] or np.any(scale == 0):
            raise ValueError("F06_INSUFFICIENT_TIMING_RANK")
        a, e = a / scale, e / scale
        s = np.linalg.svd(a, compute_uv=False)
        margin = float(s[-1] - np.linalg.norm(e))
        if margin <= 1e-12:
            raise ValueError("F06_UNCERTIFIED_TIMING_RANK")
        reports.append({"case": label, "rows": len(ix), "residualDf": len(ix) - a.shape[1],
                        "sigmaMinLowerBound": margin,
                        "conditionUpperBound": float((s[0] + np.linalg.norm(e)) / margin)})
    return reports

def time_grid(plan, duration_ratio, overhead):
    # This fixture measures positions in a normalized session, not seconds on the camera.
    starts = []
    cursor = 0.
    for i, (duration, direction) in enumerate(plan):
        exposure = 1 if duration == "D1" else duration_ratio
        padding = overhead[i]
        # Six exposures per block. Variable recovery overhead changes spacing.
        arm_delay = .45 if direction == 1 else .25
        starts.append((cursor + padding, cursor + 6*exposure + padding + arm_delay))
        cursor += 12*exposure + 2*padding + 1.1 + arm_delay
    time = np.array(starts, float)
    span = time[-1, -1] - time[0, 0]
    return (time - time[0, 0]) / span * 1.8 - .9

training = (
    (1.3, (.6, .3, 1.7, .8, .2, .5, 1.3), (11, -7, 17, -19, 2, 5, -12)),
    (2.1, (.4, 1.7, .3, .7, .1, 1., .2), (-9, 15, 5, -21, 12, 9, -6)),
    (3.4, (.1, 1.4, .1, .2, 1.8, .2, .7), (15, 14, -3, -9, 14, -13, -7)),
)
held_out = (
    (1.8, (.9, .1, 2.2, .6, .8, 1.1, .4), (7, -15, 11, 20, -8, 11, -4)),
    (2.7, (.3, .7, .2, 1.7, .9, .4, 1.5), (-4, -11, 16, -12, 10, 4, -17)),
    (3.8, (1.2, .2, 1.1, .3, .2, 1.3, .9), (19, -8, 5, 14, -12, 7, -11)),
)
time_bound = .00035
gap_bound = .25

def case(plan, fixture):
    ratio, overhead, gap = fixture
    time = time_grid(plan, ratio, overhead)
    return certify(design_matrix(plan, time, gap), time, time_bound, gap_bound)

def search():
    candidates = []
    for short in combinations(range(7), 3):
        durations = tuple("D1" if i in short else "D2" for i in range(7))
        for order in product((-1, 1), repeat=7):
            if sum(order) != 1 or sum(order[i] for i in short) != 1:
                continue
            plan = tuple(zip(durations, order, strict=True))
            mirror = tuple(("D2" if d == "D1" else "D1", -a) for d, a in plan[::-1])
            try:
                score = max(r["conditionUpperBound"] for schedule in (plan, mirror)
                            for fixture in training for r in case(schedule, fixture))
            except ValueError as exc:
                if str(exc) != "F06_UNCERTIFIED_TIMING_RANK":
                    raise
                continue
            candidates.append((score, plan, mirror))
    if not candidates:
        raise AssertionError("No robust training design")
    return len(candidates), min(candidates)

def from_previous(session):
    records = sorted((r for r in previous["reconnect"] if r["session"] == session), key=lambda r:r["pair"])
    if len(records) != 12:
        raise ValueError("F06_BASELINE_PAIR_COUNT")
    plan, gaps = [], []
    for first, last in zip(records[::2], records[1::2], strict=True):
        if first["pair"] != last["pair"] or first["duration"] != last["duration"]:
            raise ValueError("F06_BASELINE_PAIR_BINDING")
        plan.append((first["duration"], 1 if last["arm"] == "reconnect" else -1))
        gaps.append(first["syntheticGapDeltaMs"])
    return plan, gaps

def reject(callback, code):
    try:
        callback()
    except ValueError as exc:
        if str(exc) == code:
            return code
        raise
    raise AssertionError(f"Expected refusal {code}")

count, (training_score, a, b) = search()
results = []
controls = []
for session, plan in enumerate((a, b), 1):
    old, gap = from_previous(session)
    old_time = time_grid(old, 2., (.1, .4, .1, .9, 1.2, .3))
    old_matrix = design_matrix(old, old_time, gap)
    old_df = len(old_matrix) - np.linalg.matrix_rank(old_matrix)
    if old_df != 1 or len(old_matrix) - 1 - old_matrix.shape[1] != 0:
        raise AssertionError("Bad 336-frame comparator")
    hold = [case(plan, fixture) for fixture in held_out]
    if min(r["residualDf"] for rows in hold for r in rows) != 1:
        raise AssertionError("Seven-pair design failed deletion requirement")
    ratio, overhead, gap = held_out[0]
    time = time_grid(plan, ratio, overhead)
    x = design_matrix(plan, time, gap)
    expected = np.array([1.7, -.63, .22, -.45, .012])
    y = x @ expected
    errors = []
    for i in range(len(x)):
        selected = np.arange(len(x)) != i
        fitted, _, rank, _ = np.linalg.lstsq(x[selected], y[selected], rcond=None)
        if rank != x.shape[1]:
            raise AssertionError("Lossy recovery after one omitted pair")
        errors.append(float(np.max(np.abs(fitted - expected))))
    if max(errors) > 1e-12:
        raise AssertionError("Excessive error in planted test")
    controls.extend((
        reject(lambda: certify(design_matrix(plan, time, np.zeros(len(plan))), time, time_bound, gap_bound),
               "F06_INSUFFICIENT_TIMING_RANK"),
        reject(lambda: certify(design_matrix(plan, time, np.where(x[:, 0], 10., -11.)), time, time_bound, gap_bound),
               "F06_UNCERTIFIED_TIMING_RANK"),
        reject(lambda: certify(x, time, .15, gap_bound), "F06_UNCERTAIN_TIMING_ORDER"),
    ))
    results.append({
        "session": session, "syntheticPlan": [{"pair": i, "duration": d,
                  "firstArm": "remain_connected" if order == 1 else "reconnect"}
                 for i, (d, order) in enumerate(plan, 1)],
        "heldOutScenarios": hold, "sixPairComparatorResidualDf": int(old_df),
        "sixPairComparatorResidualDfAfterOneOmissionWhenFullRank": 0,
        "maxAbsFitErrorLeaveOneOut": max(errors),
        "worstHeldOutConditionUpperBound": max(r["conditionUpperBound"] for rows in hold for r in rows),
    })

report = {
    "schema": "BKL051_F06_RECONNECT_ONE_PAIR_LOSS_DESIGN_V1", "baseline336Sha256": pin,
    "syntheticTimingOnly": True, "timeUncertaintyInNormalizedSessionUnits": time_bound, "gapDifferenceUncertaintyMs": gap_bound,
    "trainingScenarios": training, "heldOutScenarios": held_out, "certifiedCandidateCount": count,
    "worstTrainingConditionUpperBound": training_score, "results": results, "negativeControls": controls,
    "minimumPairsPerSessionForFiveTermsAndOneResidualDfAfterOneOmission": 7,
    "frameBudget": {"previous": 336, "sevenPairsPerSession": 2 * (16 + 2 * 7) * 6},
    "operational": False, "cameraAcquired": False, "nativeAdmissionRequested": False, "scientificClosures": 0,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
