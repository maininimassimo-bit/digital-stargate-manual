"""Preserve BKL-046 and reconcile the raw-cube M8 spectral residual diagnostic."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def extent(numbers):
    return [min(numbers), max(numbers)]


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw = {}
    for pin in pins:
        name = pin["name"]
        assert name not in raw and pin["file"] == name + ".json"
        data = (root / "fonti" / pin["file"]).read_bytes()
        assert (len(data), digest(data), sha1(f"blob {len(data)}\0".encode()+data).hexdigest()) == (
            pin["bytes"], pin["sha256"], pin["gitBlob"]), name
        raw[name] = data
    assert raw.keys() == {"knowledge", "ledger", "spectra"}
    knowledge, prior, spectra = (json.loads(raw[name]) for name in ("knowledge", "ledger", "spectra"))
    assert knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V348"
    assert prior["schema"] == "BKL046_RESIDUAL_LEDGER_V348" and prior["knowledgeSha256"] == digest(raw["knowledge"])
    assert prior["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(prior["axes"]) == 25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"]) == 19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert len(spectra["cubes"]) == 3 and not any(spectra[key] for key in
            ("scientificClosures","nativeExecutions","psfQualified","spatialSupportChanged"))
    grids = [grid for pair in spectra["pairs"] for grid in pair["grids"]]
    selected = [grid for grid in grids if grid["descriptiveMinimumMet"]]
    assert [grid["rows"] for grid in grids] == [15,16,29,15,2,2]
    assert len(selected) == 4 and all(grid["referenceProjectionReproduced"] for grid in grids)
    labels = ["Halpha","Nii6548","Nii6583"]
    ranges = {label:extent([line["rmsDensityCoreOverWings"] for grid in selected
                            for line in grid["lines"] if line["label"] == label]) for label in labels}
    assert all(lo > 4 for lo,hi in ranges.values())
    evidence = dict(M8MuseSpectralResidual=dict(trackedAxes=["FILTER_COLOR/4","DIFFUSE_BACKGROUND/1"],
                    scope="existing exact common-sky blocks, raw FITS reproduced from both storage archives",
                    spectralChannels=len(spectra["commonWavelengthsAirAngstrom"]), supportedGrids=4,sparseGrids=2,
                    coreToWingRms=ranges, rawContinuumRms=extent([row["binsRms"] for grid in selected
                                                                 for row in grid["rawContinuum"]]),
                    physicalCauseIdentified=False, scientificClosures=0,nativeExecutions=0),
                    outstanding=["Separate astrometric, PSF, reduction and effective response effects",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V349", baseVersion=348,
                          parentSha256=digest(raw["knowledge"]), incrementV349=evidence, sourcePinsV349=pins)
    data = encode(next_knowledge)
    ledger = dict(prior, schema="BKL046_RESIDUAL_LEDGER_V349", knowledgeSha256=digest(data),
                  previousLedgerSha256=digest(raw["ledger"]), reconciliationV349=dict(
                      allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True, evidence=evidence, sourcePins=pins))
    for key in prior.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        assert prior[key] == ledger[key], key
    output.mkdir()
    (output / "conoscenza-v349.json").write_bytes(data)
    (output / "rendiconto-v349.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))