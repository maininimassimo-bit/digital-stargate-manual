"""Test how observed alternative ZTF bias/flat pairs change centered spatial contrasts."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
import warnings

BANK = Path("O:/BKL046-ZTF-Bias-Flat-Congiunti-20261207")
H = Path("U:/coordinatore-r4-bkl046")
ALIGN = Path("O:/BKL046-ZTF-Flat-Substitution-20261207")
PINS = {
    "misura.py": "00266f0cc0d980d639b412a3712a4d2ac9eeeaa62240e80017d8e9d29042eeb4",
    "riscontro.json": "462d8ebe3d123436ca3d15dfe3d33f9713b692470fc1eb5a1092a096fcc8a821",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def centered(z, np):
    return z - np.median(z, axis=-1, keepdims=True)


def spatial_pairs(poses, references, data, np):
    def p90(v):
        return float(np.percentile(np.abs(v), 90))

    results = []
    for i, j in combinations(range(len(poses)), 2):
        contrasts = data[j, :, 0] - data[i, :, 0]
        before = centered(contrasts[0], np)
        initial = p90(before)
        if initial <= 0:
            raise ValueError("Degenerate spatial contrast")
        changes = {}
        for ref, contrast in zip(references, contrasts[1:], strict=True):
            after = centered(contrast, np)
            delta = after - before
            shifts = p90(delta)
            correlation = float(np.corrcoef(before, after)[0, 1])
            changes[ref] = dict(afterCenteredP90Dn=p90(after),
                                calibrationChangeCenteredP90Dn=shifts,
                                changeOverObservedCenteredP90=shifts / initial,
                                beforeAfterSpatialCorrelation=correlation,
                                rmsRelativeChange=float(np.linalg.norm(delta) / np.linalg.norm(before)))
        results.append(dict(first=poses[i][0], second=poses[j][0], cells=contrasts.shape[-1],
                            originalGlobalMedianDn=float(np.median(contrasts[0])),
                            originalCenteredP90Dn=initial, commonCalibration=changes,
                            maximumChangeOverObservedCenteredP90=max(
                                row["changeOverObservedCenteredP90"] for row in changes.values()),
                            minimumBeforeAfterSpatialCorrelation=min(
                                row["beforeAfterSpatialCorrelation"] for row in changes.values())))
    return results


def main(output):
    prior = json.loads(pinned(BANK / "riscontro.json", PINS["riscontro.json"]))
    if prior["nativeExecutions"] or prior["scientificClosures"] or not prior["linearizedHighFrequencyStageOnly"]:
        raise ValueError("Unexpected baseline scope")
    bank = {"__name__": "pinned_calibration_bank"}
    path = BANK / "misura.py"
    exec(compile(pinned(path, PINS["misura.py"]), str(path), "exec"), bank)
    pinned(ALIGN / "misura.py", bank["ALIGNMENT"])
    api = runpy.run_path(str(ALIGN / "misura.py"))
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected numeric runtime")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    bank["self_test"](np)
    biases = bank["catalog"](H / "BKL046-ZTF-Bias-CCD08Q1-20261207", "acquisizione-bias.json",
                             bank["BIAS"], api, fits)
    flats = bank["catalog"](H / "BKL046-ZTF-Flat-CDD08Q1-20261207", "acquisizione-flat.json",
                            api["FLATS"], api, fits)
    if flats.keys() != biases.keys():
        raise ValueError("Calibration roster differs")
    science_root = H / "BKL046-MARS-ZTF-notti-indipendenti-20261206"
    science = {}
    for row in json.loads(api["checked"](science_root / "acquisizione-v3.json", api["SCIENCE"]))["inputs"]:
        science.setdefault(row["referenceId"], {})[row["role"]] = row
    headers = api["reference_headers"](ALIGN)
    fields = {}
    for field in ("Orion", "M20"):
        references = [ref for ref, (row, _) in biases.items() if row["field"] == field]
        poses, missing = bank["read_poses"](field, science, headers, science_root, biases, flats, api, fits, WCS, np)
        data, counts = bank["observations"](poses, references, biases, flats, np)
        old = bank["field_report"](poses, references, data, counts, np)
        old["omittedObservations"] = missing
        if old != prior["fields"][field]:
            raise ValueError(f"Original joint calibration replay differs: {field}")
        fields[field] = dict(commonCells=old["commonCells"], contrasts=spatial_pairs(poses, references, data, np))
    result = dict(schema="BKL046_ZTF_CALIBRATION_CENTERED_SPATIAL_V1", fields=fields,
                  oldGlobalReportReplayExact=True, sources=PINS,
                  independentOpticalDoseMeasured=False, fullPipelineRerun=False, nativeExecutions=0,
                  scientificClosures=0)
    raw = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
