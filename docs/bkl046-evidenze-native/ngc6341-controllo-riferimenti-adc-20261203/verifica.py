"""Replay the two-short-exposure comparison and add clean-long matched controls."""
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys


SOURCE = "abc86098b098385ecc991f6481ce8a86c04837ec7694bf22e44e265a0b162d69"
RECEIPT = "8545ed660133be076c75c5455843ef680a50091c1d1cef9a424c7d14a79aaf71"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different input {path.name}")
    return raw


def compare_controls(np, records, candidates, adc, report, metrics):
    clean_report = report(candidates)
    clean = {index: records[index] for index in candidates if index in records}
    pairs = {}
    for label, flagged in (("without4096", False), ("with4096", True)):
        targets = {i: records[i] for i in adc if bool(adc[i] & 4096) == flagged and i in records}
        selected = []
        for index, (chip, xy, amp, delta) in targets.items():
            alternatives = []
            for other, (ref_chip, ref_xy, ref_amp, ref_delta) in clean.items():
                if chip != ref_chip:
                    continue
                distance = math.dist(xy, ref_xy)
                log_ratio = abs(math.log(amp / ref_amp))
                if distance <= 512 and log_ratio <= math.log(1.2):
                    alternatives.append((log_ratio, distance, other, ref_delta))
            if alternatives:
                _, distance, other, control = min(alternatives)
                selected.append((other, delta, control, distance))
        differences = [target - control for _, target, control, _ in selected]
        pairs[label] = {
            "measuredADC": len(targets),
            "matchedADC": len(selected),
            "uniqueControls": len({item[0] for item in selected}),
            "adcInMatchedPairs": metrics(np, [item[1] for item in selected]),
            "controlsInMatchedPairs": metrics(np, [item[2] for item in selected]),
            "pairedDifferencePercentagePoints": (
                100 * statistics.median(differences) if differences else None
            ),
            "medianDetectorDistancePixels": (
                statistics.median(item[3] for item in selected) if selected else None
            ),
        }
    return {"cleanLong": clean_report, "matched": pairs}


def run(source, prior, inputs, replica):
    program = pinned(source, SOURCE).decode()
    expected = json.loads(pinned(prior, RECEIPT))
    ids = "    ids = sorted(adc)"
    record = "            ratios.append((brief_amp / .5079) / (five_amp / 5.0) - 1)"
    output = '    with output.open("x", encoding="utf-8", newline="\\n") as out:'
    amendments = {
        ids: '    CONTROLS = [i for i, status in enumerate(states[0]) if status == "MEASURED"]\n'
             '    if len(CONTROLS) != 1085 or any(i in adc for i in CONTROLS):\n'
             '        raise ValueError("Clean control set differs")\n'
            '    ids = sorted(adc) + CONTROLS',
        '            coords = project(wcs, sky)\n'
        '            coords += np.column_stack((np.ones(len(sky)), (coords-2048)/2048)) @ np.asarray(fit["coefficients"])':
            '            projected_groups = []\n'
            '            for subset in (sky[:len(adc)], sky[len(adc):]):\n'
            '                coords = project(wcs, subset)\n'
            '                coords += np.column_stack((np.ones(len(subset)), (coords-2048)/2048)) @ np.asarray(fit["coefficients"])\n'
            '                projected_groups.append(coords)\n'
            '            coords = np.concatenate(projected_groups)',
        record: record + '\n            RECORDS[index] = (short["chip"], short["xy"], five_amp, ratios[-1])',
        "[i for i in ids if not adc[i] & 4096]": "[i for i in sorted(adc) if not adc[i] & 4096]",
        "[i for i in ids if adc[i] & 4096]": "[i for i in sorted(adc) if adc[i] & 4096]",
        output: '    NEW.update(compare_controls(np, RECORDS, CONTROLS, adc, report, shared["metrics"]))\n'
                + output,
    }
    for before, after in amendments.items():
        if program.count(before) != 1:
            raise ValueError("Frozen experiment differs")
        program = program.replace(before, after)
    env = {"__name__": "pinned_adc_experiment", "__file__": str(source),
           "NEW": {}, "RECORDS": {}, "compare_controls": compare_controls}
    exec(compile(program, str(source), "exec"), env)
    env["main"](*inputs, replica)
    if json.loads(replica.read_bytes()) != expected:
        raise ValueError("Previous ADC result did not reproduce")
    return {
        "schema": "BKL046_NGC6341_ADC_SHORT_REFERENCE_MATCHED_CONTROL_V1",
        "sourceSha256": SOURCE,
        "receiptSha256": RECEIPT,
        "baselineReproduced": True,
        "matchingRule": "Same physical chip, detector distance <=512 px, 5 s amplitude ratio in [1/1.2,1.2]. "
                        "Minimize absolute log amplitude difference, then distance, then index; with replacement.",
        "controls": env["NEW"],
        "absoluteFluxVerified": False,
        "longADCFluxRecoveryTested": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }


if __name__ == "__main__":
    source, prior, *inputs, replica, out = map(Path, sys.argv[1:])
    observation = run(source, prior, inputs, replica)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(observation, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
