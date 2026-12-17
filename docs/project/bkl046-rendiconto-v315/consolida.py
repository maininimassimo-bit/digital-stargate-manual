"""Append the frozen photometry plan and technical R4 replica evidence."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False,
                       ensure_ascii=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, pin) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == pin, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent, previous = documents["knowledge"], documents["ledger"]
    linked, r4 = documents["bindings"], documents["r4"]
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in previous["axes"]}
    owners = {row["id"]: row for row in previous["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V314"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V314"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and len(axes) == len(previous["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(previous["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")
    require(linked["schema"] == "BKL046_PHOTOMETRY_REVIEW_BINDINGS_V1"
            and linked["comparisonMode"] == "numericParityOnIdenticalInputs"
            and not linked["nativeLaunchAllowed"] and not linked["canonicalAdmissionRequested"]
            and linked["scientificClosures"] == 0
            and not r4["nativeRuntimeUsed"] and not r4["canonicalAdmissionRequested"],
            "EVIDENCE_SCOPE")
    visits = {row["key"]: row["stars"] for row in linked["visits"]}
    require(len(visits) == len(linked["visits"]) == r4["success"]["visits"] == 14
            and len([key for key, count in visits.items() if key.startswith("orion/") and count == 79]) == 4
            and len([key for key, count in visits.items() if key.startswith("m20/") and count == 30]) == 10
            and sum(visits.values()) == linked["verifiedStars"] == 616
            and 2*linked["verifiedStars"] == linked["expectedMagnitudes"] == r4["success"]["numericEndpoints"],
            "JOINED_COVERAGE")
    require(r4["success"]["frames"] == 121 and 0 <= r4["success"]["maxDelta"] <= 1e-8
            and r4["success"]["allWindowsClosed"] and r4["success"]["releaseVerified"]
            and r4["altered"] == dict(rejected=True,noCustodyResidue=True,reservationRetained=True),
            "REPLICA_EVIDENCE")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V315",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(nativePhotometryPreparation=dict(
                                visits=len(visits),distinctVisitStars=linked["verifiedStars"],fits=2*len(visits),
                                comparedMagnitudes=r4["success"]["numericEndpoints"],
                                confirmedFrames=r4["success"]["frames"],maximumParityDeltaMag=r4["success"]["maxDelta"],
                                isolatedCoordinatorReleaseVerified=True,retentionOnAlteredResultVerified=True,
                                nativeRuntimeUsed=False,canonicalAdmissionRequested=False,
                                remaining=linked["remaining"]), limits=[
                                    "The parity comparison is on frozen samples and is not an accuracy claim.",
                                    "The application-side graphical windows were witnesses; the FITS custodian and coordinator ran in isolation.",
                                    "No scientific acceptance or canonical permission follows from the replica.",
                                ])))
    ledger = deepcopy(previous)
    scoped_axes = [axis for axis in ledger["axes"] if axis["id"] == "PSF_PIXEL/3"]
    require(len(scoped_axes) == 1 and scoped_axes[0]["open"]
            and "additionalEvidenceV315" not in scoped_axes[0], "LEDGER_SCOPE")
    scoped_axes[0]["additionalEvidenceV315"] = dict(references=["bindings", "r4"], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V315", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV315=dict(sources=sources, criteriaSupplemented=["PSF_PIXEL/3"],
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] == "PSF_PIXEL/3":
            del axis["additionalEvidenceV315"]
    del reverse["reconciliationV315"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v315.json", knowledge), ("rendiconto-v315.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
