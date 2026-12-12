"""Fit the unsaturated wings of real ACS ADC-clipped sources against two exposures."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "abc86098b098385ecc991f6481ce8a86c04837ec7694bf22e44e265a0b162d69"
RECEIPT = "8545ed660133be076c75c5455843ef680a50091c1d1cef9a424c7d14a79aaf71"
WING = "bb196c0ed5dfd053263172dd8294936671baf11afcc591f1af845a3e0f06a3d8"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different input {path.name}")
    return raw


def extend_capture(original):
    def capture(np, sci, dq, xy, chip):
        baseline = original(np, sci, dq, xy, chip)
        if baseline is None:
            return None
        x, y = np.rint(xy).astype(int)
        height, width = sci.shape
        if not (6 <= x < width-6 and 6 <= y < height-6):
            return baseline
        dy, dx = np.mgrid[-6:7, -6:7]
        r2 = dx*dx + dy*dy
        annulus = (r2 > 9) & (r2 <= 36)
        baseline["wing"] = {
            "xy": xy.copy(), "chip": int(chip), "x": x + dx[annulus], "y": y + dy[annulus],
            "data": sci[y-6:y+7, x-6:x+7][annulus].astype(float),
            "good": dq[y-6:y+7, x-6:x+7][annulus] == 0,
            "pam": 1.0,
        }
        return baseline
    return capture


def measure(np, model, methods, stamps, metrics, estimate):
    grouped = {}
    for label, flagged in (("without4096", False), ("with4096", True)):
        rows = [item for item in stamps.values() if bool(item[0] & 4096) == flagged]
        outputs = {}
        for variant in ("fixed", "free"):
            comparisons = []
            supports = []
            for _, core_ratio, five, brief, saturated in rows:
                wings = [item.get("wing") for item in (five, brief, saturated)]
                if any(wing is None for wing in wings):
                    continue
                valid = wings[0]["good"] & wings[1]["good"] & wings[2]["good"]
                supports.append(int(valid.sum()))
                amplitudes = [estimate(np, methods, model, wing, valid, variant == "free")
                              for wing in wings]
                if any(amp is None for amp in amplitudes):
                    continue
                rate5, rate1, rate90 = (value/seconds for value, seconds in
                                         zip(amplitudes, (5, .5079, 90), strict=True))
                comparisons.append((rate90/rate5-1, rate90/rate1-1, rate1/rate5-1, core_ratio,
                                    min(rate1, rate5) <= rate90 <= max(rate1, rate5)))
            outputs[variant] = {
                "candidateSources": len(rows),
                "validAllThree": len(comparisons),
                "refusals": len(rows)-len(comparisons),
                "minimumSharedWingPixels": min(supports),
                "longOverFiveSeconds": metrics(np, [row[0] for row in comparisons]),
                "longOverSubsecond": metrics(np, [row[1] for row in comparisons]),
                "subsecondOverFiveSecondsWing": metrics(np, [row[2] for row in comparisons]),
                "subsecondOverFiveSecondsCore": metrics(np, [row[3] for row in comparisons]),
                "withinBothShortRates": sum(row[4] for row in comparisons),
                "within10PercentOfBoth": sum(max(abs(row[0]), abs(row[1])) <= .10 for row in comparisons),
            }
        grouped[label] = outputs
    return grouped


def run(source, receipt, wing, inputs, replica):
    program = pinned(source, SOURCE).decode()
    baseline = json.loads(pinned(receipt, RECEIPT))
    wing_env = {"__name__": "pinned_wing_fit", "__file__": str(wing)}
    exec(compile(pinned(wing, WING), str(wing), "exec"), wing_env)
    edits = {
        "    shared = load_mask(mask)": "    shared = load_mask(mask)\n"
                                      '    shared["capture"] = extend_capture(shared["capture"])',
        "    adc = {}": "    adc = {}\n    SATURATED = {}",
        "                adc[index] = flags":
            "                adc[index] = flags\n                SATURATED[index] = stamp",
        "            ratios.append((brief_amp / .5079) / (five_amp / 5.0) - 1)":
            "            ratios.append((brief_amp / .5079) / (five_amp / 5.0) - 1)\n"
            "            TRIPLES[index] = (adc[index], ratios[-1], short, brief, SATURATED[index])",
        '    with output.open("x", encoding="utf-8", newline="\\n") as out:':
            '    WINGS.update(measure(np, model, epsf_methods, TRIPLES, shared["metrics"], estimate))\n'
            '    with output.open("x", encoding="utf-8", newline="\\n") as out:',
    }
    for before, after in edits.items():
        if program.count(before) != 1:
            raise ValueError("Frozen experiment differs")
        program = program.replace(before, after)
    env = {"__name__": "pinned_adc_experiment", "__file__": str(source),
           "extend_capture": extend_capture, "TRIPLES": {}, "WINGS": {},
           "measure": measure, "estimate": wing_env["estimate"]}
    exec(compile(program, str(source), "exec"), env)
    env["main"](*inputs, replica)
    if len(env["TRIPLES"]) != 307 or json.loads(replica.read_bytes()) != baseline:
        raise ValueError("Two short references did not reproduce")
    return {
        "schema": "BKL046_NGC6341_ADC_WINGS_TWO_REFERENCES_V1",
        "sourceSha256": SOURCE,
        "receiptSha256": RECEIPT,
        "wingFitCodeSha256": WING,
        "baselineReproduced": True,
        "validShortCorePairs": 307,
        "radialRule": "3 < radius <= 6 px; DQ zero at the same integer offsets in all three exposures",
        "minimumPixels": 32,
        "pamCorrectionUsed": False,
        "groups": env["WINGS"],
        "absoluteFluxVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }


if __name__ == "__main__":
    source, receipt, wing, *inputs, replica, out = map(Path, sys.argv[1:])
    observation = run(source, receipt, wing, inputs, replica)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(observation, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
