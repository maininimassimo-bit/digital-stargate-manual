"""Consolidate exact MARS engineering and input evidence without closing science axes."""
import hashlib
import json
from pathlib import Path
import sys

SOURCES = "fca892ce4caad20ca39521f47241845149566f2b2f833df990f4af143d231f4e"
COVERAGE = {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
            "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path, pin):
    raw = path.read_bytes()
    require(sha(raw) == pin, f"Source differs: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main(folder, output):
    sources = read(folder / "fonti.json", SOURCES)
    data = {name: read(folder / name, source["sha256"]) for name, source in sources.items()}
    ledger = data["rendiconto-v276.json"]
    parent = data["conoscenza-v276.json"]
    require(ledger["coverage"] == COVERAGE and len(ledger["axes"]) == 25
            and all(row["open"] for row in ledger["axes"])
            and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
            and len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            and ledger["knowledgeSha256"] == sources["conoscenza-v276.json"]["sha256"]
            and not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"],
            "Unexpected parent scope")

    replica = data["replica-r4.json"]
    cases = replica["cases"]
    require(len(cases) == 11 and [name for name, case in cases.items() if case["releaseReceiptVerified"]] == ["normal"]
            and all(case["replicaReservationRetained"] == (name != "normal") for name, case in cases.items())
            and cases["nonZeroExit"]["exitCode"] == 17 and replica["canonicalStateIdentical"]
            and not replica["canonicalAdmissionRequested"] and replica["nativeExecutions"] == 0,
            "Replica report does not establish the expected boundaries")
    pjsr = data["pjsr-gaia-ntfs.json"]
    require(len(pjsr["negativeCases"]) == 12 and len(pjsr["gaiaNegativeCases"]) == 4
            and "gaiaAdmissionLost" in pjsr["gaiaNegativeCases"]
            and pjsr["terminalReadbackSent"] and pjsr["gaiaProcessSimulated"] and pjsr["nativeHostSimulated"]
            and pjsr["nativeExecutions"] == 0 and not pjsr["admissionRequested"],
            "Unexpected PJSR qualification")
    inputs = data["input-nativi.json"]
    all_files = [item for group in inputs["files"].values() for item in group]
    require(len(all_files) == inputs["fileCount"] == 44
            and sum(item["bytes"] for item in all_files) == inputs["totalBytesRead"] == 14006866722
            and inputs["files"]["candidatePjsr"][0]["sha256"] == pjsr["combinedSha256"]
            and not inputs["nativeCatalogProfileObserved"] and not inputs["nativeFilterAndQeObserved"]
            and not inputs["pixInsightStarted"] and not inputs["admissionRequested"],
            "Input report claims results beyond readback")
    scm = data["scm.json"]
    require(scm["status"] == "ELEVATION_CANCELLED_BY_WINDOWS" and not scm["elevatedWorkerReady"]
            and not scm["temporaryServicePresent"] and not scm["temporaryInstallPresent"]
            and not scm["session0Qualified"] and scm["canonicalServiceState"] == "Stopped"
            and not scm["canonicalActiveReservationPresent"] and scm["pixInsightProcessCount"] == 0,
            "Unexpected SCM attempt outcome")

    findings = {
        "marsR4ReplicaV2": {
            "classification": "ISOLATED_R4_WINDOWS_CUSTODY",
            "source": sources["replica-r4.json"],
            "caseOutcomes": {name: {"terminal": case["terminal"], "isolatedRelease": case["releaseReceiptVerified"]}
                             for name, case in cases.items()},
            "boundary": "Il modello, le proprietà SPFC e la diagnosi sono sintetici. Il rilascio riguarda il registro isolato.",
        },
        "marsPjsrGaiaNtfsV3": {
            "classification": "COMPOSED_PJSR_WITH_SIMULATED_NATIVE_HOST",
            "source": sources["pjsr-gaia-ntfs.json"], "pjsrSha256": pjsr["combinedSha256"],
            "negativeCases": pjsr["negativeCases"], "gaiaNegativeCases": pjsr["gaiaNegativeCases"],
            "boundary": "La composizione riunisce i controlli R4 durante Gaia e la ricevuta terminale M20 v2. Il launcher nativo resta incompleto.",
        },
        "marsFrozenInputReadback": {
            "classification": "FULL_BYTE_READBACK_OF_FROZEN_SCOPE",
            "source": sources["input-nativi.json"], "fileCount": len(all_files), "totalBytesRead": inputs["totalBytesRead"],
            "boundary": "Le impronte dei file sono verificate. Catalogo caricato, risposta ZTF r, QE, calibrazione e output nativi restano da osservare.",
        },
        "marsScmSession0": {
            "classification": "ELEVATION_CANCELLED_BY_WINDOWS",
            "source": sources["scm.json"], "session0Qualified": False,
            "nextEvidence": "Consenso Windows durante la qualifica del servizio temporaneo. Poi qualificare e revisionare il launcher prima dell'ammissione R4.",
        },
    }
    axes = {
        "FILTER_COLOR/2": ["marsFrozenInputReadback", "marsPjsrGaiaNtfsV3"],
        "DIFFUSE_BACKGROUND/2": ["marsR4ReplicaV2"],
    }
    owners = {
        "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": list(findings),
        "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": ["marsR4ReplicaV2", "marsPjsrGaiaNtfsV3", "marsScmSession0"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": list(findings),
    }
    for records, mapping in ((ledger["axes"], axes), (ledger["ownerCriteria"], owners)):
        require(mapping.keys() <= {row["id"] for row in records}, "Missing ledger rows")
        for row in records:
            if row["id"] in mapping:
                row["additionalEvidenceV277"] = {"references": mapping[row["id"]], "statusChanged": False}

    knowledge = {"schema": "BKL046_KNOWLEDGE_ADDENDUM_V277", "baseVersion": parent["baseVersion"],
                 "parentSha256": sources["conoscenza-v276.json"]["sha256"],
                 "delivery": parent["delivery"], "additions": findings,
                 "finalKnowledgeAccepted": False, "scientificClosures": 0}
    raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V277", previousLedgerSha256=sources["rendiconto-v276.json"]["sha256"],
                  knowledgeSha256=sha(raw), scientificClosuresAdded=0,
                  reconciliationV277={"sourceIndexSha256": SOURCES, "sources": sources, "findings": findings,
                                      "axesSupplemented": sorted(axes), "ownerCriteriaSupplemented": sorted(owners)})
    output.mkdir()
    with (output / "conoscenza-v277.json").open("xb") as stream:
        stream.write(raw)
    with (output / "rendiconto-v277.json").open("xb") as stream:
        stream.write(encode(ledger))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
