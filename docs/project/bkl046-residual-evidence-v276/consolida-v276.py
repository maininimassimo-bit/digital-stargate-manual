"""Bind the catalogue proximity replay to the BKL-046 evidence ledger."""
import hashlib
import json
from pathlib import Path
import sys

PARENT = "74ce128043cd00d8e2d13507b2d03bdb8a5ce83b"
SOURCE = "fdee37274a43395b4aa096ac40df29f619e6f992"
PINS = {
    "rendiconto-v275.json": "0388cea52ccf6685c388943db94975ab0462954709927ed57324d05949038dbf",
    "conoscenza-v275.json": "f0b2770897c17c63281e33c03cc93af706d24a5b65e69623bd2b784a18cca3d3",
    "riscontro.json": "e8e1c3f61adfb8b097b68154558fc382e4edd8919a4a270decce73aa4da8c3f5",
}
COVERAGE = {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
            "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def addendum(folder, output):
    inputs = {}
    for name, pin in PINS.items():
        raw = (folder / name).read_bytes()
        if sha(raw) != pin:
            raise ValueError(f"Evidence changed: {name}")
        inputs[name] = raw
    if (folder / "replay.json").read_bytes() != inputs["riscontro.json"]:
        raise ValueError("Replay diverges")
    ledger = json.loads(inputs["rendiconto-v275.json"])
    parent = json.loads(inputs["conoscenza-v275.json"])
    source = json.loads(inputs["riscontro.json"])
    if (ledger["coverage"] != COVERAGE or ledger["knowledgeSha256"] != PINS["conoscenza-v275.json"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])
            or len({row["id"].partition("/")[0] for row in ledger["axes"]}) != 7
            or len(ledger["ownerCriteria"]) != 19
            or not all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            or ledger["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or source["scientificClosures"] or source["nativeAssociationValidated"] or source["pixInsightStarted"]):
        raise ValueError("Evidence scope or open status changed")

    fields = {}
    for field in ("Orion", "M20"):
        fields[field] = {}
        for limit in ("14.91", "19.5"):
            row = source["fields"][field][limit]
            strata = row["sourceNeighbourStrata"]
            for key in ("records", "aboveAllOwnControls"):
                if sum(group["all"][key] for group in strata.values()) != row["total"][key]:
                    raise ValueError("Proximity counts do not reconcile")
                for group in strata.values():
                    if group["all"][key] != group["controlWithin7Px"][key] + group["noControlWithin7Px"][key]:
                        raise ValueError("Control proximity counts do not reconcile")
            fields[field][limit] = {"commonSupport": row["total"],
                                    "nearestAbove12PxAndAllControlsAbove7Px": strata["above12Px"]["noControlWithin7Px"]}

    finding = {
        "classification": "OFFLINE_DESCRIPTIVE_CATALOG_PROXIMITY",
        "source": {"commit": SOURCE, "path": "docs/project/bkl046-ztf-gaia-catalog-proximity-20261206/riscontro.json",
                   "sha256": PINS["riscontro.json"], "replayByteIdentical": True},
        "fields": fields,
        "scope": "Contrasto pre-SPFC sul supporto comune. La distanza è calcolata per le posizioni Gaia SP positive nel cono esteso con G quantizzata ≤19,5.",
        "pending": "Isolamento fotometrico, abbinamento nativo, contributi diffusi e validità delle misure calibrate post-SPFC.",
    }
    mapped = {"PSF_PIXEL/4", "DIFFUSE_BACKGROUND/3"}
    if {row["id"] for row in ledger["axes"]} & mapped != mapped:
        raise ValueError("Target axes absent")
    for row in ledger["axes"]:
        if row["id"] in mapped:
            row["additionalEvidenceV276"] = {"reference": "ztfGaiaCatalogProximity", "scientificClosure": False}
    knowledge = {"schema": "BKL046_KNOWLEDGE_ADDENDUM_V276", "baseVersion": parent["baseVersion"],
                 "parentCommit": PARENT, "parentSha256": PINS["conoscenza-v275.json"], "delivery": parent["delivery"],
                 "additions": {"ztfGaiaCatalogProximity": finding}, "finalKnowledgeAccepted": False, "scientificClosures": 0}
    raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V276", previousLedgerSha256=PINS["rendiconto-v275.json"],
                  knowledgeSha256=sha(raw), scientificClosuresAdded=0,
                  reconciliationV276={"sourcePins": PINS, "finding": finding, "axesSupplemented": sorted(mapped)})
    output.mkdir()
    with (output / "conoscenza-v276.json").open("xb") as stream:
        stream.write(raw)
    with (output / "rendiconto-v276.json").open("xb") as stream:
        stream.write(encode(ledger))


if __name__ == "__main__":
    addendum(*(Path(arg) for arg in sys.argv[1:]))
