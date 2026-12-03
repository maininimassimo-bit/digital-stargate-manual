from hashlib import sha256
import json
from pathlib import Path
import sys

INPUT_SHA = "2ce76f4b259fb2734706cc7a13f095943e6a391b6a5ba04f4f9976433d92c5ef"
MODES = ("psf", "aperture3", "aperture7")


def analyze(rows, expected_count, np):
    source_ids = {row["gaiaSource"] for row in rows}
    sectors = np.array([row["sector"] for row in rows])
    if len(rows) != expected_count or len(source_ids) != len(rows):
        raise ValueError("Unexpected Gaia source inventory")
    if sectors.shape != (len(rows), 2) or not np.isin(sectors, range(4)).all():
        raise ValueError("Invalid spatial sectors")
    x, y = sectors.T
    groups = {
        "parity": (x + y) % 2, "sector": x + 4*y,
        "quadrant": x//2 + 2*(y//2), "x_stripe": x, "y_stripe": y,
    }
    synth = np.array([row["syntheticPhotonsM2Sec"] for row in rows])
    if not np.isfinite(synth).all() or (synth <= 0).any():
        raise ValueError("Invalid synthetic Gaia flux")
    result = {}
    for mode in MODES:
        ratio = np.array([row[mode]["measuredDnSec"] for row in rows]) / synth
        if not np.isfinite(ratio).all() or (ratio <= 0).any():
            raise ValueError("Invalid photometric sample")
        log_ratio = np.log(ratio)
        result[mode] = {}
        for label, assignment in groups.items():
            predicted = np.full(len(rows), np.nan)
            gain_errors = np.full(len(rows), np.nan)
            details = []
            for group in range({"parity": 2, "sector": 16}.get(label, 4)):
                held = assignment == group
                if held.sum() < 5 or (~held).sum() < 5:
                    details.append({"group": group, "held": int(held.sum()),
                                    "training": int((~held).sum()), "medianResidualPercent": None})
                    continue

                reference = np.median(log_ratio[~held])
                predicted[held] = 100 * np.expm1(log_ratio[held] - reference)
                perturbed = 100 * np.expm1(np.log(1.02 * ratio[held]) - reference)
                gain_errors[held] = 100 * ((100 + perturbed)/(100 + predicted[held]) - 1) - 2
                details.append({"group": group, "held": int(held.sum()),
                                "training": int((~held).sum()),
                                "medianResidualPercent": float(np.median(predicted[held]))})
            if label == "parity":
                previous = np.array([row[mode]["heldOutResidualPercent"] for row in rows])
                if not np.allclose(predicted, previous, rtol=0, atol=1e-10):
                    raise ValueError("Archived parity residuals failed replay")
            if np.nanmax(np.abs(gain_errors)) > 1e-9:
                raise ValueError("Fixed reference lost injected gain")
            medians = [item["medianResidualPercent"] for item in details if item["medianResidualPercent"] is not None]
            result[mode][label] = {
                "groups": details, "scoredSources": int(np.isfinite(predicted).sum()),
                "p90AbsResidualPercent": float(np.nanpercentile(np.abs(predicted), 90)),
                "groupMediansRangePercent": [min(medians), max(medians)],
                "maxInjectedGainErrorPercentagePoints": float(np.nanmax(np.abs(gain_errors))),
            }
    return result


def main(source, deps, protocol, out):
    sys.path.insert(0, str(deps))
    import numpy as np

    raw = source.read_bytes()
    if sha256(raw).hexdigest() != INPUT_SHA:
        raise ValueError("Archived per-source input does not match pin")
    rows = json.loads(raw)["results"]
    fields = {name: analyze(rows[name]["records"], count, np)
              for name, count in (("Orion", 255), ("M20", 311))}
    report = {"inputSha256": INPUT_SHA, "protocolSha256": sha256(protocol.read_bytes()).hexdigest(),
              "fields": fields, "nativeExecutions": 0, "scientificClosures": 0}
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
