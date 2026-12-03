from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw


def check_bounds(values, aa, bb, rim, np):
    # The aperture mean remains on the original common support.
    z = np.sort(values[bb])
    missing = int(rim.sum()) - len(z)
    total = len(z) + missing
    middle = ((total - 1) // 2, total // 2)
    lo = None if middle[0] < missing else float(np.mean([z[i-missing] for i in middle]))
    hi = None if middle[-1] >= len(z) else float(np.mean([z[i] for i in middle]))
    mean = float(np.mean(values[aa]))
    lower = None if hi is None else mean - hi
    upper = None if lo is None else mean - lo
    seen = mean - float(np.median(z))
    assert (lower is None or lower <= seen) and (upper is None or seen <= upper)
    state = "POSITIVE" if lower is not None and lower > 0 else (
            "NEGATIVE" if upper is not None and upper < 0 else "SIGN_NOT_IDENTIFIED")
    full = None
    if np.isfinite(values[rim]).all():
        full = mean - float(np.median(values[rim]))
        assert (lower is None or lower <= full) and (upper is None or full <= upper)
    return dict(observedRim=len(z), missingRim=missing, contrast=seen,
                lower=lower, upper=upper, sign=state, fullRimSignCheckContrast=full)


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    parent = archive / "BKL046-30Dor-MUSE-contrasto-pose-brevi-20261203"
    pin = "85e9d5d2ae013de56d4ab28d1f8c0fcc95ad8d310c1d9e4a9ef908b3b2092443"
    baseline_pin = "51e3ba17bc2840e2e256754a0a70b19ad1c120fe24cfa4bac4a102e365dca59a"
    code = pinned(parent / "confronta.py", pin).decode()
    expected = json.loads(pinned(parent / "riscontro.json", baseline_pin))
    anchor = "                cases.append(record)"
    if code.count(anchor) != 1:
        raise ValueError("Parent replay boundary absent")
    insertion = """
                    record["rimBounds"] = {
                        name: check_bounds(v, aa, bb, rim, np) for name, v in im.items()
                    }
                    va, vc = chosen["DECam-N662"]
                    for label, scale in scales.items():
                        value = np.where(np.isfinite(va), va, vc * scale)
                        record["rimBounds"]["MUSE-N662-" + label] = check_bounds(value, aa, bb, rim, np)
"""
    code = code.replace(anchor, insertion + anchor)
    code, marker, _ = code.partition('    with (directory/"riscontro.json").open')
    if not marker:
        raise ValueError("Parent report boundary absent")
    scope = {"__file__": str(parent / "confronta.py"), "check_bounds": check_bounds}
    exec(compile(code + "    return result\n", str(parent / "confronta.py"), "exec"), scope)
    report = scope["main"]()
    tested = []
    summary = {}
    for row in report["rows"]:
        bounds = row.pop("rimBounds", None)
        if bounds is None:
            continue
        tested.append(dict(pair=row["pair"], radius=row["radius"], wfc3=row["wfc3"], bounds=bounds))
        for name, item in bounds.items():
            group = ("MUSE-N662" if name.startswith("MUSE-") else
                     "DeMCELS" if name.startswith("LMC_") else
                     "WFPC2" if name.startswith("u5") else "WFC3")
            count = summary.setdefault(group, Counter())
            count[item["sign"]] += 1
            if item["fullRimSignCheckContrast"] is not None:
                count["fullRimChecks"] += 1
                if item["fullRimSignCheckContrast"] * item["contrast"] <= 0:
                    count["signDifferencesOnFullRim"] += 1
    if report != expected or len(tested) != 44:
        raise ValueError("Historical 44-case report did not replay exactly")
    result = dict(schema="BKL046_30DOR_SHARP_RIM_MEDIAN_BOUNDS_V1",
                  baselineSha256=baseline_pin, parentSha256=pin,
                  exactHistoricalReplay=True, summary=summary, rows=tested,
                  absolutePhotometryQualified=False, nativeExecutions=0, scientificClosures=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()