"""Measure four frozen target fields with the prior paired-noise protocol."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "02aa5f70c166925f94664ef348f24fd984df29f2432330dec8d83e895009c39c"
SCORER = "5d33a02922c273c07931acc0d82e950787cf24c9dd7c90a89744c6ce51982045"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, sha):
    raw = path.read_bytes()
    if pin(raw) != sha:
        raise ValueError("Input mismatch: " + path.name)
    return raw


def module(raw, name):
    scope = {"__name__": "frozen_analysis"}
    exec(compile(raw, name, "exec"), scope)
    return scope


def run(root, deps, base):
    p = json.loads(read(root / "protocollo.json", PLAN))
    descriptor = json.loads(read(root / "coorte-finale-2003.json", p["cohortSha256"]))
    acquired = json.loads(read(root / "acquisizione.json", p["acquisitionSha256"]))
    assert acquired["cohortSha256"] == p["cohortSha256"]
    training = json.loads(read(base / "BKL046-IGAPS-varianza-trasferimento-campi-v1" / "riscontro.json",
                               p["sourceTrainingSha256"]))["fieldMeasurements"]
    sys.argv.insert(1, str(deps))
    pair = module(read(base / "BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1" / "misura.py",
                       p["pairMeasureSha256"]), "paired_noise")
    pair["MAP"] = root
    evaluator = module(read(base / "BKL046-IC1805-IGAPS-varianza-indipendente-v1" / "misura.py",
                            SCORER), "source_estimator")
    priors = {
        epoch: {size: evaluator["models"](
            [row["apertures"][str(size)] for row in training[f"0834-{epoch}"]["tiles"]])
            for size in p["apertures"]}
        for epoch in (2003, 2013)
    }
    empty = [pair["np"].array([], dtype=float)] * 5
    records = {}
    tests = []
    for field in descriptor["fields"]:
        family = field["family"]
        if family not in p["fields"]:
            raise ValueError("Unexpected target field")
        a, b = field["runs"]
        inputs = {run: sorted((row for row in acquired["frames"] if row["run"] == run),
                              key=lambda row: row["ccd"]) for run in (a,b)}
        assert all([row["ccd"] for row in rows] == [1,2,3,4] for rows in inputs.values())
        others = [pair["load"](root / "frames", row, acquired["confidence"]) for row in inputs[b]]
        found = []
        counts = {}
        for row in inputs[a]:
            frame = pair["load"](root / "frames", row, acquired["confidence"])
            stats, tiles = pair["paired_tiles"](frame, others, empty)
            counts[row["ccd"]] = dict(stats)
            for tile in tiles:
                sky = frame["wcs"].pixel_to_world(*tile["center"]).icrs
                tile["sky"] = [float(sky.ra.deg), float(sky.dec.deg)]
                found.append(tile)
        records[family] = {"tiles":found,"selection":counts,"runs":[a,b]}
        for side in p["apertures"]:
            rows = [{"ccd":tile["ccd"],"center":tile["center"],"sky":tile["sky"],
                     "prediction":{"source-normalized_cross":priors[2003][side]["normalized_cross"],
                                   "source-2013":priors[2013][side]["normalized_cross"]},
                     "truth":tile["apertures"][side]["difference"]} for tile in found]
            tests.append({"field":family,"side":side,"rows":rows})
        print(family, len(found), flush=True)
    path = root / "riscontro-input.json"
    pair["seal"](path, {"fieldMeasurements":records,"validation":tests})
    source_pin = pin(path.read_bytes())
    print("INPUT_SHA256", source_pin, flush=True)

    # Keep the v105 models and scoring byte-exact. Replace only input loading,
    # since the target measurements have just been produced for this cohort.
    raw = read(base / "BKL046-IGAPS-calibrazione-locale-sparsa-v1" / "misura.py",
               p["calibrationScriptSha256"]).decode()
    old = '    plan = pinned(root / "protocollo.json", PLAN)\n    report = pinned(source, plan["sourceSha256"])'
    replacement = ('    plan = pinned(root / "protocollo.json", PLAN)\n'
                   f'    report = pinned(source, "{source_pin}")')
    assert raw.count(old) == 1
    assert raw.count('PLAN = "15c520c895a9938de0f5614c839406d02e3c639b6ab7eb7c0884687a63365c69"')==1
    ratios = '                    keys = list(ratios[0])'
    extension = """                    cross = obs["prediction"]["source-2013"]
                    cross_at_one = tests[1][key]["prediction"]["source-2013"]
                    cross_factor = (cross / cross_at_one) / (transferred / transferred_at_one)
                    for sample in ratios:
                        sample["transfer2013"] = cross / truth
                        sample["scaleAtOne2013"] = sample["scaleAtOne"] * cross_factor
"""
    assert raw.count(ratios)==1
    raw = raw.replace(ratios,extension+ratios)
    scorer = module(raw.replace(old,replacement).replace(
        "15c520c895a9938de0f5614c839406d02e3c639b6ab7eb7c0884687a63365c69",PLAN).encode(), "prospective_scorer")
    scorer["main"](root, path, root)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
