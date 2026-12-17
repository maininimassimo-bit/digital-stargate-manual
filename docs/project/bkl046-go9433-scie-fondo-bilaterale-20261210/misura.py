"""Reproduce the full-chip flagged components and vary only the fitted background."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "BKL046-GO9433-scie-contributo-flag-20261203"
PROGRAM = "8c427bb0785a204011322357ed26b837fd2a540018407dff56fe749c1ecdf1ba"
BASELINE = "83c5c5def96e1ad187616df012813c9887a01ba379b451b007dff2e67c9c97cf"
PLAN = "9dabf237e1f18f34cce25cfd79a0a1d79ee5668ee36214817b0a2c7d6f920a35"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def alternatives(positions, dq, sci, pam, baseline):
    import numpy as np

    batches = {}
    for y, x in positions:
        batches.setdefault(y, []).append(x)
    xmin, xmax = min(x for _, x in positions), max(x for _, x in positions)
    rows = []
    for original in baseline:
        gap, width = original["flankGap"], original["flankWidth"]
        if original["status"] != "DIAGNOSTIC_COUNTS_ONLY":
            rows.append({"gap": gap, "status": original["status"]})
            continue
        left = np.arange(xmin - gap - width + 1, xmin - gap + 1)
        right = np.arange(xmax + gap, xmax + gap + width)
        estimates = {method: [[], []] for method in ("left", "right", "linear")}
        largest = 0.0
        for y, xs in batches.items():
            good = [(dq[y, side] == 0) & np.isfinite(sci[y, side]) for side in (left, right)]
            if any(int(mask.sum()) < width // 2 for mask in good):
                raise ValueError("Frozen background coverage did not reproduce")
            l, r = (float(np.median(sci[y, side[mask]])) for side, mask in zip((left, right), good, strict=True))
            lx, rx = (float(np.median(side[mask])) for side, mask in zip((left, right), good, strict=True))
            largest = max(largest, abs(l - r))
            for x in xs:
                fits = {"left": l, "right": r, "linear": l + (r - l) * (x - lx) / (rx - lx)}
                for method, background in fits.items():
                    recorded = float((sci[y, x] - background) * pam[y, x])
                    estimates[method][int(dq[y, x] != 256)].append(recorded)
        totals = {}
        for method, values in estimates.items():
            only, mixed = (float(np.sum(group)) for group in values)
            total = only + mixed
            if not np.isfinite(total) or total <= 0:
                raise ValueError("Invalid component counts after background change")
            totals[method] = {"only256RecordedElectrons": only, "mixedRecordedElectrons": mixed,
                              "allRecordedElectrons": total, "mixedRecordedFraction": mixed / total,
                              "totalRelativeChange": total / original["allRecordedElectrons"] - 1}
        rows.append({"gap": gap, "status": "DIAGNOSTIC_COUNTS_ONLY", "maxSameRowFlankDifference": largest,
                     "backgroundModels": totals})
    return rows


if __name__ == "__main__":
    archive, dependencies, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    source = PARENT / "verifica.py"
    api = {"__name__": "pinned_component_counts", "__file__": str(source)}
    exec(compile(checked(source, PROGRAM), str(source), "exec"), api)
    prior = json.loads(checked(PARENT / "riscontro.json", BASELINE))
    measure = api["diagnostic"]
    models = []

    def wrapped(positions, dq, sci, pam):
        baseline = measure(positions, dq, sci, pam)
        models.append(alternatives(positions, dq, sci, pam, baseline))
        return baseline

    api["diagnostic"] = wrapped
    with TemporaryDirectory(prefix="go9433-bilateral-flanks-") as work:
        sys.argv = [str(source), work, str(archive), str(dependencies)]
        api["main"]()
        report = json.loads((Path(work) / "riscontro.json").read_bytes())
    if report != prior or len(models) != 4:
        raise ValueError("Frozen count diagnostic differs")
    for observation, background in zip(report["observations"], models, strict=True):
        observation["backgroundAlternatives"] = background
    report.update(schema="BKL046_GO9433_EXTENDED_TRAIL_BILATERAL_BACKGROUND_V1", protocolSha256=PLAN,
                  priorReportSha256=BASELINE)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")
