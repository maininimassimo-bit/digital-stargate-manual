"""Extend the immutable BKL-046 ledger with bounded evidence; close no criteria."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PINS = {
    "ledger-v274.json": "94ed3b6f581eaaa4d8bd6a7b409afb6fa51ee412d858d86f10d58f697a9b535d",
    "knowledge-v274.json": "fba574822801cbcc50aabc0964c28ff92ed5b339dd286e591b64cc4890113f35",
    "contrast.json": "9879ddc82dcbf554aa05d88817d34e1b004258823aa617ea49e398f40b86d7e3",
    "mars.json": "63213b8a1564de53b650950e74cd4acf29d05d7b49645aaab42377fc01d8c3d3",
    "v571-git.json": "d7c61dbebc334275eb52be3476bbf06bf2b2b3b521d1c79659d5d48e1055a76b",
    "scm-attempt.json": "d307af986c67ac5f72f1008dcbaf80743364e6b19d37870dadae787e39b881b1",
}

ANCHORS = {
    "ledger-v274.json": ("d5eadb7e5db53daccd0127a40ba6ea062ed13c23", "docs/project/bkl046-residual-evidence-v274/rendiconto-v274.json"),
    "knowledge-v274.json": ("d5eadb7e5db53daccd0127a40ba6ea062ed13c23", "docs/project/bkl046-residual-evidence-v274/conoscenza-v274.json"),
    "contrast.json": ("d5eadb7e5db53daccd0127a40ba6ea062ed13c23", "docs/project/bkl046-ztf-gaia-contrasto-locale-20261206/riscontro-aggregato.json"),
    "mars.json": ("834039d12e3ee23289c28e90ea0d61cc44d44182", "docs/project/bkl046-mars-v13-evidenze-vm-20261206/riscontro-aggregato.json"),
}
EXPECTED_COVERAGE = {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
                     "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7}


def read(root, name):
    raw = (root / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Evidence differs: {name}")
    return json.loads(raw.decode("utf-8-sig"))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def main(evidence, output):
    data = {name: read(evidence, name) for name in PINS}
    ledger, parent = data["ledger-v274.json"], data["knowledge-v274.json"]
    if (ledger["coverage"] != EXPECTED_COVERAGE or len(ledger["axes"]) != 25
            or len(ledger["ownerCriteria"]) != 19 or not all(row["open"] for row in ledger["axes"])
            or not all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            or len(Counter(row["id"].partition("/")[0] for row in ledger["axes"])) != 7
            or ledger["knowledgeSha256"] != PINS["knowledge-v274.json"]
            or ledger["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]):
        raise ValueError("Parent ledger does not preserve the open scope")
    contrast, mars = data["contrast.json"], data["mars.json"]
    if (contrast["usesNativePhotometry"] or contrast["isDetectionOrAssociationRate"]
            or contrast["scientificClosures"] or mars["scientificClosures"] or mars["productionQualified"]):
        raise ValueError("Evidence scope promoted")
    counts = {}
    for field in ("Orion", "M20"):
        counts[field] = {}
        for limit in ("14.91", "19.5"):
            row = contrast["fields"][field][limit]
            count = {key: row[key] for key in ("onImage", "fractionalQualitySupportAtGaia",
                        "exactCommonSupport", "aboveEveryOwnControl")}
            if not (0 <= count["aboveEveryOwnControl"] <= count["exactCommonSupport"]
                    <= count["fractionalQualitySupportAtGaia"] <= count["onImage"]):
                raise ValueError("Contrast support denominators invalid")
            count["medianPairedContrastDifference"] = row["pairedIndexDifferenceQuantiles10_50_90"][1]
            counts[field][limit] = count
    v571, scm = data["v571-git.json"], data["scm-attempt.json"]
    if (v571["mixedPayloadDistributionVerified"] or v571["publisherInvoked"] or scm["session0Qualified"]
            or scm["temporaryServicePresent"] or scm["status"] != "ELEVATION_CANCELLED_BY_WINDOWS"):
        raise ValueError("Historical transport or SCM status differs")
    findings = {
        "ztfGaiaContrast": {"classification": "OFFLINE_DESCRIPTIVE_COMMON_SUPPORT", "fields": counts,
            "limits": "Indice di contrasto locale pre-SPFC. Gli anelli possono sovrapporsi e i controlli non attestano isolamento, rilevamento, associazione, SNR o conservazione del flusso.",
            "nextEvidence": "In prova ammessa verificare catalogo, risposta ZTF r, QE, calibratori associati, PSF e fotometria appaiata."},
        "marsQualification": {"classification": "GRAPHICAL_FIXTURE_AND_PREPRODUCTION_CONTROLS",
            "realQtPreflightCases": mars["witnessPreflight"], "realQtOrderlyClosures": mars["orderlyRealWitnessCloses"],
            "firstCloseFailure": mars["unexplainedCloseTrialFailureBeforeDecision"], "scmQualified": False,
            "nextEvidence": "Collaudare il servizio temporaneo con token ristretto e DPAPI dopo consenso Windows, poi qualificare l'autorità di produzione, le revisioni e l'ammissione R4."},
        "apiProbeR4": {"classification": "MONOTONIC_DELIVERY_AND_RECEIPT_REPLICA",
            "nextEvidence": "Rifare preflight, ARB e RQ sull'esatto launcher finale. Il test di guardia prima di PostMessage non è un comando reale."},
        "historicalV571": {"classification": "PARTIAL_REMOTE_BYTE_READBACK",
            "directMembers": v571["directMembersByteMatched"], "nestedOccurrences": v571["nestedMembersByteMatched"],
            "uniqueRemoteBlobs": v571["matchedDistinctRepositoryBlobsReadBack"], "completeRemoteCapsule": False,
            "nextEvidence": "Per gli archivi misti determinare destinatari e uso autorizzati, poi verificare il recupero remoto integrale."},
    }
    notes = {
        "DIFFUSE_BACKGROUND/3": "Registrato un confronto descrittivo del contrasto in anelli con DQ zero. Restano separati gradiente, contaminazione, bordi e risposta diffusa assoluta.",
        "PSF_PIXEL/4": "Il contrasto alle coordinate Gaia preseleziona un insieme con segnale centrale, senza misurare isolamento, separazione o corretto abbinamento.",
    }
    owner_suffixes = {
        "CONSOLIDATED_KNOWLEDGE_FILE_04": ["ztfGaiaContrast", "marsQualification", "apiProbeR4"],
        "CONSOLIDATED_KNOWLEDGE_FILE_05": ["ztfGaiaContrast", "marsQualification"],
        "CONSOLIDATED_KNOWLEDGE_FILE_06": ["historicalV571"],
        "COMPLETE_GITHUB_TRANSFER_03": ["ztfGaiaContrast", "marsQualification", "historicalV571"],
        "COMPLETE_GITHUB_TRANSFER_06": ["historicalV571"],
        "COMPLETE_GITHUB_TRANSFER_07": ["historicalV571"],
        "COMPLETE_GITHUB_TRANSFER_08": ["historicalV571"],
    }
    for axis in ledger["axes"]:
        if axis["id"] in notes:
            axis["additionalEvidenceV275"] = {"reference": "ztfGaiaContrast", "scope": notes[axis["id"]]}
    for requirement in ledger["ownerCriteria"]:
        links = owner_suffixes.get(requirement["id"].removeprefix("OWNER_FINAL_"))
        if links:
            requirement["additionalEvidenceV275"] = links
    anchors = {key: {"commit": commit, "path": path, "sha256": PINS[key]}
               for key, (commit, path) in ANCHORS.items()}
    knowledge = {"schema": "BKL046_KNOWLEDGE_ADDENDUM_V275", "baseVersion": parent["baseVersion"],
                 "parentSha256": PINS["knowledge-v274.json"], "sourcePins": PINS,
                 "remoteReadback": anchors, "delivery": parent["delivery"], "additions": findings,
                 "finalKnowledgeAccepted": False, "scientificClosures": 0}
    raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V275", previousLedgerSha256=PINS["ledger-v274.json"],
                  knowledgeSha256=hashlib.sha256(raw).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV275={"sourcePins": PINS, "remoteReadback": anchors, "findings": findings,
                                      "axesSupplemented": sorted(notes), "ownerCriteriaSupplemented": len(owner_suffixes)})
    output.mkdir()
    write(output / "conoscenza-v275.json", raw)
    write(output / "rendiconto-v275.json", encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
