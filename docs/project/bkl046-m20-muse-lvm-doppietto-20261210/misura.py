"""Use the nitrogen doublet to diagnose the paired MUSE/LVM ratio gap."""

from hashlib import sha256
from itertools import product
import json
from math import log
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "43bed2310a4989841cc10234087777410842602e035cb41c0401df4a6834f1be"
SOURCE = "b3f8e4ed9c53686d4447996f330927b3438c893324c35cadca5319cae66f8724"
BASELINE = "ccfa29b68c4be7eee12c5fc4a1b1b442d98a0a357a1c4ae7b7e6e347284196f4"
ACQUISITION = {
    "acquisizione.json": "45b58e0053a29f9795bb1efd8635033c75175ee58e8b7a4b9619dc13d1a3ba33",
    "secondo-tentativo/acquisizione.json": "7ba4658c892cb5849baaaafdd6ca0c0a1ac77509229f9fc97be8bb7ed15f09ce",
}
KEYS = ("nii6548ToHalpha", "nii6583ToHalpha", "niiDoublet")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pinned input changed: {path.name}")
    return raw


def compare(muse, lvm):
    nominal = {key: log(muse["nominal"][key] / lvm["nominal"][key]) for key in KEYS}
    pairs = [{key: log(a[key] / b[key]) for key in KEYS}
             for a, b in zip(muse["trials"], lvm["trials"], strict=True)]
    for row in [nominal, *pairs]:
        if abs(row[KEYS[0]] + row[KEYS[2]] - row[KEYS[1]]) > 2e-15:
            raise ValueError("Logarithmic decomposition differs")
    results = {}
    for key in KEYS:
        values = [row[key] for row in pairs]
        results[key] = {"museNominal": muse["nominal"][key], "lvmNominal": lvm["nominal"][key],
                        "nominalLogGap": nominal[key], "pairedLogGapRange": [min(values), max(values)],
                        "positiveTrials": sum(value > 0 for value in values),
                        "negativeTrials": sum(value < 0 for value in values)}
    return results


def main():
    raw, runtime, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    inherited = ROOT.parent / "BKL046-M20-MUSE-LVM-Copertura-Estesa-20261209"
    source = inherited / "misura.py"
    checked(source, SOURCE)
    baseline = json.loads(checked(inherited / "misure-finali.json", BASELINE))
    cutouts = raw / inherited.name
    for relative, expected in ACQUISITION.items():
        checked(cutouts / relative, expected)
    lvm = raw / "BKL046-M20-LVM-Fibre-15922-20261209/lvm15922.fits"
    control = raw / "BKL046-M20-MUSE-SODA-Fibra1658-20261209/ritaglio.fits"
    integrator = ROOT.parent / "BKL046-M20-MUSE-Sensibilita-Spettrale1658-20261209/misura.py"
    api = runpy.run_path(str(source))
    namespace = api["main"].__globals__
    measure = api["measure"]
    collected = []

    def capture(data, integrate):
        baseline_result = measure(data, integrate)
        wave, flux, variance, lines, _ = data
        realigned = lines + (baseline_result["centroidHalphaAngstrom"] - lines[1])
        trials = [integrate(wave, flux, variance, realigned, degree, 6.5, width, offset, False)
                  for degree, width, offset in product((1, 2), (3.75, 4.5, 5.), (-.5, 0., .5))]
        collected.append({"nominal": baseline_result, "trials": trials})
        return baseline_result

    namespace["measure"] = capture
    replayed = api["main"](cutouts, lvm, integrator, control)
    if replayed != baseline:
        raise ValueError("Exact baseline comparison failed")
    apertures = [*replayed["apertures"], replayed["control"]]
    if len(apertures) != 7 or len(collected) != 14 or not all(row["measured"] for row in apertures):
        raise ValueError("Frozen aperture coverage changed")
    rows = [{"fiber": row["fiber"], "cube": row["cube"],
             "coverage": row["coverage"], "ratios": compare(muse, lvm)}
            for row, muse, lvm in zip(apertures, collected[::2], collected[1::2], strict=True)]
    result = {"schema": "BKL046_M20_MUSE_LVM_DOUBLET_PAIRED_V1",
              "protocolSha256": PLAN, "baselineSha256": BASELINE,
              "exactBaselineReproduced": True, "matchedPerturbationsPerAperture": 18,
              "apertures": rows, "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
