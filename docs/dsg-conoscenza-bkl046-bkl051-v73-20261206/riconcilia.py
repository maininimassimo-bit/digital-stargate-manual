"""Reconcile public evidence for MUSE grid sizing and BKL-051 recovery and storage."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "364c7d1c43c71bdc52e0988ad4e3c39fc0b7d6fc"
DOC = "docs/project/"
MATRIX = DOC + "bkl046-matrice-chiusura-riscontri-v34-20261206/matrice.json"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v72-20261206/conoscenza.json"
SOURCES = {
    "abi": ("bkl046-a826-scipost-abi-griglia-20261206/riscontro.json",
            "bed21bd5adb97289a478510c90c97a60e04753ba47092046bdc4dccdeb1c91ba"),
    "xisf": ("bkl051-f06-originale-specifica-xisf-20261206/riscontro-specifica.json",
             "6c2ecdecfc632f42d42c8d4e642d55a6c942b750c12a7192312853ed4589587d"),
    "copy": ("bkl051-f06-prova-copia-runtime-su-k-20261206/riscontro.json",
             "d6f1c2a70393cb2c859a25602d6e724e2e79370258a236f297c9a8b7fedbcfa8"),
    "capacity": ("bkl051-f06-capacita-candidata-288-20261206/riscontro.json",
                 "4280e4fdb21d20b85747688bd165257c28b8f3ade76d55b970ffbc32108d4709"),
    "noise": ("bkl051-f06-rumore-trasferimento-date-20261206/riscontro.json",
              "d49c4f49e0c47a096454b4cfd936780ef4e7404922f71349916e949bdfe38cbd"),
    "readback": ("bkl046-rilettura-dipendenze-v72-20261206/riscontro.json",
                 "fe8fd1d0831e52a1c59fff581a8a959727a36bacd4d1cb039e62b439761b0191"),
}


def pin(path,raw):
    return dict(path=path,gitBlob=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
                length=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def remote(path,digest):
    item=json.loads(subprocess.check_output(
        ["gh","api",f"repos/{REPO}/contents/{path}?ref={HEAD}"],timeout=25))
    raw=base64.b64decode(item["content"])
    key=pin(path,raw)
    if (item["path"],item["size"],item["sha"],key["sha256"])!=(path,key["length"],key["gitBlob"],digest):
        raise ValueError(f"{path}: published fingerprint differs")
    return key,json.loads(raw)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key,reviewedEvidence=evidence,measuredDomain=domain,
                supported=observed,remaining=remaining,
                reviewScope="Riscontro riproducibile con ingressi e impronte fissati. Criterio ancora aperto.")


def main(directory):
    previous, knowledge = remote(PRIOR, "9a506e959e366aa362666bf615eaa584af521157b3fd7fbd5d79ce9ee1480cba")
    matrix_pin, matrix = remote(knowledge["annexedClosureMatrix"]["path"],
                                "c407c3e37bdab012f0c6ef0232077ef3b86ac3019f5efb00b07a904ad60fc119")
    assert matrix_pin == knowledge["annexedClosureMatrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V33"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7, 25, 19, 0, 0)
    assert all(row["open"] for row in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {name: remote(DOC + path, digest) for name, (path, digest) in SOURCES.items()}
    at = {name: pair[0] for name, pair in data.items()}

    abi, xisf, copy, capacity, noise, readback = (data[key][1] for key in SOURCES)
    assert abi["compiledIndexBytes"] == 8 and len(abi["historicalGeometryCases"]) == 4
    assert not (abi["liveMappedLibraryRead"] or abi["measuredLiveRss"] or abi["scientificClosure"])
    allocation = [pose["explicitPayloadGiB"] for pose in abi["historicalGeometryCases"]]
    assert 15.67 < min(allocation) < max(allocation) < 15.70
    matrix["evidenceByAxis"].append(axis(
        "DIFFUSE_BACKGROUND/3", [at["abi"]], "Pacchetto Debian MUSE A826 e geometria storica di quattro pose.",
        "Nel pacchetto ufficiale la mappa densa usa otto byte per indice. La stima esplicita vale 15,67–15,69 GiB.",
        "Misurare la memoria durante il nuovo run e confrontare i cinque cubi includendo ricampionamento e LSF.",
    ))
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V34",
                  previousClosureMatrix=matrix_pin, githubReadBackTip=HEAD,
                  latestKnowledgeReconciliation=previous)
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    k46 = knowledge["BKL046"]
    k46["a826ResamplingStorageScenario"] = {
        "evidence": [k46["a826ResamplingStorageScenario"]["evidence"], at["abi"]],
        "compiledIndexBytes": 8, "explicitAllocationGiBRange": [min(allocation), max(allocation)],
        "conditionalOnHistoricalGeometry": True, "newRunMemoryMeasured": False,
    }
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 176
    k46["publicReadbackAnonymousV72"] = {"evidence": at["readback"], "verifiedPins": 176}

    k51 = knowledge["BKL051"]
    history = k51["f06HistoricalByteReconstruction"]
    assert (history["stagedObjects"], history["historicAliasesMapped"]) == (2724, 10968)
    assert xisf["newVerifiedObjects"] == xisf["newMappedHistoricAliases"] == xisf["originalRevision"] == 1
    assert (xisf["verifiedObjectsAtLeast"], xisf["expectedObjects"]) == (2725, 2749)
    assert (xisf["mappedHistoricAliasesAtLeast"], xisf["expectedHistoricAliases"]) == (10969, 10995)
    assert not xisf["nativeReplay"]
    history.update(stagedObjects=2725, historicAliasesMapped=10969, missingObjects=24,
                   countsAreVerifiedSnapshot=True, recoveredHistoricXisfSpecification=at["xisf"])
    history["evidence"].append(at["xisf"])

    assert (copy["fileBytes"], capacity["historicalFileBytesEach"], capacity["slots"]) == (11895808, 11895808, 288)
    assert (copy["sourceFsyncAndReopened"] and copy["destinationFsyncAndReopened"]
            and copy["duplicateWriteRefused"] and copy["temporaryObjectsRemoved"])
    assert not (copy["candidateEntryExecuted"] or copy["productionQualified"] or copy["admissionRequested"]
                or capacity["physicalCapturePerformed"] or capacity["admissionRequested"])
    assert capacity["localRuntimeMarginForSingleCampaignBytes"] > 0 > capacity["localRuntimeMarginForTwoCopiesBytes"]
    k51["f06StorageCandidate288"] = {
        "evidence": [at["capacity"], at["copy"]], "historicalFrameBytes": copy["fileBytes"],
        "physicalKCopyWithPinnedNodeVerified": True, "sameDestinationOverwriteRefused": True,
        "campaignBytesScenario": capacity["oneCampaignFilesOnlyBytes"],
        "localTwoCopiesFitUnderScenario": False, "actualCandidateCaptureQualified": False,
    }
    assert noise["pairCount"] == 28 and noise["relativeDiagnosticOnly"]
    assert not noise["physicalGainQualified"] and not noise["illuminationMonitorUsed"]
    k51["f06HistoricalTwoDateRelativeNoise"] = {
        "evidence": at["noise"], "independentFlatPairs": 28,
        "comparedFilters": len(noise["filters"]), "physicalGainQualified": False,
    }
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V73", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], previous, *at.values()])
    directory.mkdir()
    for name, payload in (("matrice.json", mbytes), ("conoscenza.json", encode(knowledge))):
        with (directory / name).open("xb") as file:
            file.write(payload)
        print(name, hashlib.sha256(payload).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
