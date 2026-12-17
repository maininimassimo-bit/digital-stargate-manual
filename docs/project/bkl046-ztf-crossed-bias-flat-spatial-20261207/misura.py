"""Test crossed ZTF bias and flat substitutions over the same sky cells."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import warnings

SPATIAL = Path("O:/BKL046-ZTF-Calibrazione-Residui-Spaziali-20261207")
PINS = {
    "misura.py": "fc5be1c3ffb6f2e86c240989edba078218ca342aecd0f26fbc81cd35d31be5f7",
    "riscontro.json": "1f420ba4416210cd66f8bb6eebf4108ea5f9f18fb7e82bc5c39e7f5cc32c6baa",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def execute():
    spatial_file = SPATIAL / "misura.py"
    spatial = {"__name__": "pinned_spatial_bank"}
    exec(compile(pinned(spatial_file, PINS["misura.py"]), str(spatial_file), "exec"), spatial)
    prior = json.loads(pinned(SPATIAL / "riscontro.json", PINS["riscontro.json"]))
    if prior["nativeExecutions"] or prior["scientificClosures"] or not prior["oldGlobalReportReplayExact"]:
        raise ValueError("Unexpected baseline scope")
    bank_file = spatial["BANK"] / "misura.py"
    bank = {"__name__": "pinned_paired_calibration_bank"}
    exec(compile(pinned(bank_file, spatial["PINS"]["misura.py"]), str(bank_file), "exec"), bank)
    alignment = spatial["ALIGN"]
    pinned(alignment / "misura.py", bank["ALIGNMENT"])
    api = runpy.run_path(str(alignment / "misura.py"))
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected numeric runtime")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    bank["self_test"](np)
    h = spatial["H"]
    biases = bank["catalog"](h / "BKL046-ZTF-Bias-CCD08Q1-20261207", "acquisizione-bias.json",
                             bank["BIAS"], api, fits)
    flats = bank["catalog"](h / "BKL046-ZTF-Flat-CDD08Q1-20261207", "acquisizione-flat.json",
                            api["FLATS"], api, fits)
    if flats.keys() != biases.keys():
        raise ValueError("Calibration roster differs")
    science_root = h / "BKL046-MARS-ZTF-notti-indipendenti-20261206"
    science = {}
    for row in json.loads(api["checked"](science_root / "acquisizione-v3.json", api["SCIENCE"]))["inputs"]:
        science.setdefault(row["referenceId"], {})[row["role"]] = row
    headers = api["reference_headers"](alignment)

    fields = {}
    for field in ("Orion", "M20"):
        refs = [ref for ref, (row, _) in biases.items() if row["field"] == field]
        if len(refs) != 4 or any("|" in ref for ref in refs):
            raise ValueError("Unexpected field roster")
        pairs = {f"{b}|{f}": (b, f) for b, f in product(refs, repeat=2)}
        # The copied dictionaries point at the same calibration arrays used by the original bank.
        crossed_biases = {**biases, **{key: biases[b] for key, (b, _) in pairs.items()}}
        crossed_flats = {**flats, **{key: flats[f] for key, (_, f) in pairs.items()}}
        poses, missing = bank["read_poses"](field, science, headers, science_root, biases, flats, api, fits, WCS, np)
        data, _ = bank["observations"](poses, list(pairs), crossed_biases, crossed_flats, np)
        diagonal = [0, *[1 + list(pairs).index(f"{r}|{r}") for r in refs]]
        diagonal_only = spatial["spatial_pairs"](poses, refs, data[:, diagonal], np)
        if diagonal_only != prior["fields"][field]["contrasts"]:
            raise ValueError(f"Observation-matched calibration replay differs: {field}")
        extended = spatial["spatial_pairs"](poses, list(pairs), data, np)
        summaries = []
        paired_indices = [(i, j) for i in range(len(poses)) for j in range(i + 1, len(poses))]
        for (i, j), old, new in zip(paired_indices, diagonal_only, extended, strict=True):
            best_ref = max(new["commonCalibration"], key=lambda key:
                           new["commonCalibration"][key]["changeOverObservedCenteredP90"])
            bias_id, flat_id = pairs[best_ref]
            median_contrasts = np.median(data[j, 1:, 0] - data[i, 1:, 0], axis=-1)
            shifts = np.abs(median_contrasts - new["originalGlobalMedianDn"])
            contrast_maps = spatial["centered"](data[j, 1:, 0] - data[i, 1:, 0], np)
            single_map = {"bias": [], "flat": []}
            for first_index, (first_bias, first_flat) in enumerate(pairs.values()):
                for second_index, (second_bias, second_flat) in enumerate(pairs.values()):
                    if first_index >= second_index:
                        continue
                    if first_bias == second_bias:
                        changed = "flat"
                    elif first_flat == second_flat:
                        changed = "bias"
                    else:
                        continue
                    delta = contrast_maps[second_index] - contrast_maps[first_index]
                    single_map[changed].append(float(np.percentile(np.abs(delta), 90)))
            if any(len(values) != 24 for values in single_map.values()):
                raise ValueError("Incomplete fixed-other-component calibration comparisons")
            summaries.append(dict(
                first=new["first"], second=new["second"], commonCells=new["cells"],
                previousMaximumRatio=old["maximumChangeOverObservedCenteredP90"],
                crossedMaximumRatio=new["maximumChangeOverObservedCenteredP90"],
                observedCenteredP90Dn=new["originalCenteredP90Dn"],
                maximumGlobalMedianChangeDn=float(shifts.max()),
                maximumCenteredChangeVaryOneMapP90Dn={key: max(value) for key, value in single_map.items()},
                previousMinimumSpatialCorrelation=old["minimumBeforeAfterSpatialCorrelation"],
                crossedMinimumSpatialCorrelation=new["minimumBeforeAfterSpatialCorrelation"],
                maximizingCalibration=dict(biasFrom=bias_id, flatFrom=flat_id, crossNight=bias_id != flat_id),
            ))
        fields[field] = dict(commonCells=data.shape[-1], summaries=summaries, allCombinations=extended,
                             excludedObservations=missing)
    return dict(schema="BKL046_ZTF_CALIBRATION_CROSSED_SPATIAL_V1", fields=fields,
                sources=PINS, sameNightMatchedReportReplayExact=True, calibrationPairsPerField=16,
                fullPipelineRerun=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    raw = (json.dumps(execute(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
