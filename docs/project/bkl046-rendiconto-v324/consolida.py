"""Append held noise measurements to the BKL-046 knowledge and ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    documents = {}
    for name, pin in pins.items():
        raw = (root / "fonti" / f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest() == pin["sha256"], f"Source changed: {name}")
        documents[name] = json.loads(raw)
    parent, previous, held, pseudo, visits, zwo, canon = (documents[name] for name in
        ("knowledge", "ledger", "held", "pseudo", "visits", "zwo", "canon"))
    names = ["held", "pseudo", "visits", "zwo", "canon"]
    need(previous["knowledgeSha256"] == pins["knowledge"]["sha256"]
         and previous["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and not previous["completeGithubTransferVerified"] and not previous["finalKnowledgeAccepted"]
         and all(documents[name]["nativeExecutions"] == documents[name]["scientificClosures"] == 0
                 for name in names), "Unexpected predecessor or source scope")

    def index(rows):
        return {(r["cutout"],tuple(r["window"]),tuple(r["pixel"]),r["apertureWidth"]) for r in rows}
    need(index(held["results"]) == index(pseudo["cases"])
         and len(index(held["results"])) == len(held["results"]) == len(pseudo["cases"]) == 684
         and pseudo["continuumReportReplayed"] and not pseudo["windowsCertifiedNull"],
         "MUSE continuum and pseudo-line cases do not reconcile")
    need(len(visits["geometry"]) == 4 and len(visits["results"]) == 96
         and len(visits["excluded"]) == 74 and sum(r["heldCases"] for r in visits["abstentions"]) == 6
         and not visits["certifiedAstrophysicalNull"], "Unexpected repeated-visit coverage")
    need(zwo["pairsPerSeries"] == 7 and zwo["pairedTileBandPhaseCases"] == 2520
         and canon["rosters"]["biases"]["pairs"] == 5 and canon["rosters"]["darks"]["pairs"] == 8
         and canon["pairedTileBandPhaseCases"] == 2340 and not canon["excluded"],
         "Unexpected detector coverage")

    def sensor_summary(doc, group):
        panel = doc["summary"][group]["3"]
        need(panel["phaseXY"] == [0.5,0.5], "Unexpected half-pixel phase")
        return panel
    evidence = dict(
        references=names,
        museUnseenSpectralBands=dict(pairedContinuumAndPseudoLineCases=684,
            continuum=held["summary"], pseudoLine=pseudo["summary"]),
        museRepeatedVisits=dict(differenceCases=96, summary=visits["summary"], exclusions=len(visits["excluded"]),
                                heldAbstentions=sum(r["heldCases"] for r in visits["abstentions"])),
        halfPixelDetectorCalibration=dict(
            zwo180s=sensor_summary(zwo,"dark"),zwo3s=sensor_summary(zwo,"shortDark"),
            canon60s=sensor_summary(canon,"darks"),canon1s=sensor_summary(canon,"biases")),
        supportedDecision="Preserve shared input weights when propagating variance through the tested bilinear operator. Treat local MUSE residual covariance as a diagnostic with field and aperture limits.",
        limits=["The two detector archives cover dark exposures and offline kernels.",
                "MUSE visit differences can retain structure from seeing, flux calibration or sky.",
                "Neither the fractions outside nominal bands nor the aperture counts constitute independent acquisition-level confidence intervals."],
        stillRequired=["Native measurements with the frozen operator and independent controls.",
                       "Acquisition-level uncertainty and controlled signal-dependent coverage."],
    )
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V324",baseVersion=parent["baseVersion"],
        parentSha256=pins["knowledge"]["sha256"],delivery=parent["delivery"],dependencies=parent["dependencies"],
        scientificClosures=0,finalKnowledgeAccepted=False,additions=dict(heldNoiseUncertainty=evidence)))
    ledger=deepcopy(previous)
    axes=[row for row in ledger["axes"] if row["id"]=="NOISE_FLUX/3"]
    need(len(axes)==1 and axes[0]["open"] and "additionalEvidenceV324" not in axes[0],"Unexpected axis state")
    axes[0]["additionalEvidenceV324"]=dict(references=names,statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V324",previousLedgerSha256=pins["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV324=dict(sources=pins,criteriaSupplemented=["NOISE_FLUX/3"],
                      scope="Held MUSE pseudo-line intervals, visit differences and offline detector controls"))
    recovered=deepcopy(ledger)
    for row in recovered["axes"]:
        if row["id"]=="NOISE_FLUX/3":
            del row["additionalEvidenceV324"]
    del recovered["reconciliationV324"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        recovered[key]=previous[key]
    need(recovered==previous,"Unexpected change outside the reconciliation")
    output.mkdir()
    for name,raw in (("conoscenza-v324.json",knowledge),("rendiconto-v324.json",encode(ledger))):
        with (output/name).open("xb") as stream:
            stream.write(raw)
        print(name,sha256(raw).hexdigest())

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
