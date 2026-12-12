"""Bind the ZTF archive replay and sector analysis to the closure matrix."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "5a7dd7ebd23d1e7f7296e2e210e47eeceac15b66"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v60-20261206/conoscenza.json"


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=20))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: GitHub readback differs")
    return record, json.loads(raw)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


EPOCH = "bkl046-mars-ztf-epoche-controllo-20261206"
PAIRED_HASH = "ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054"


def main(directory):
    prior, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v23-20261206/matrice.json")
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v59-20261206/conoscenza.json")
    assert prior["sha256"] == "0239f4020bc8e5bffbcae6a852a4cc3bfbdf556f1b00ab9359b6432672ce6584"
    assert previous["sha256"] == "e630c2af5e9a7f9237c685ac60b2b313cb47168485557787dff2c26cfb2be649"
    assert matrix["latestKnowledgeReconciliation"] == previous
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) == (7, 25, 19, 0, 0)
    assert (knowledge["openFamilies"], knowledge["openAxes"], knowledge["openOwnerCriteria"]) == (7, 25, 19)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    references = [prior, previous]

    def project(folder, name):
        record, data = remote(f"docs/project/{folder}/{name}")
        references.append(record)
        return record, data

    paired, _ = project(EPOCH, "ripetibilita.json")
    compact, bg = project(EPOCH, "fondo-sintesi.json")
    gradients, _ = project(EPOCH, "gradienti.json")
    replay_record, replay = project("bkl046-mars-ztf-epoche-riproduzione-pubblica-20261206", "riscontro-archivio.json")
    sectors_record, sectors = project("bkl046-mars-ztf-settori-esclusi-20261206", "settori.json")
    assert paired["sha256"] == sectors["pairedInputSha256"] == PAIRED_HASH
    assert len(replay["fitsVerified"]) == 16 and len(replay["githubFiles"]) == 11
    assert all(f["origin"] == "verified_local_copy" for f in replay["fitsVerified"])
    assert replay["existingScienceArchiveUsed"] and not replay["originalCatalogueSelectionReplayed"]
    assert not replay["nativePixInsightExecution"] and not sectors["nativePixInsightExecution"]
    assert sectors["exploratory"] and not sectors["confidenceIntervalsEstimated"]
    hashes = {r["report"]: r["sha256"] for r in replay["replayedReports"]}
    assert hashes == {
        "ripetibilita.json": PAIRED_HASH,
        "fondo.json": bg["fullReportSha256"],
        "fondo-sintesi.json": compact["sha256"],
        "gradienti.json": gradients["sha256"],
    }
    ranges = {}
    for field in sectors["fields"]:
        comparisons = [c["commonAcrossThreeEpochs"] for c in field["controls"]]
        assert len(comparisons) == 3 and all(c["stars"] == field["commonStars"] for c in comparisons)
        assert all(sum(f["testStars"] for f in c["folds"]) == c["stars"] for c in comparisons)
        values = {
            "registrationP95Pixels": [c["pooled"]["registrationPixels"]["p95Abs"] for c in comparisons],
            "fluxR3P90Fraction": [c["pooled"]["flux"]["3"]["p90Abs"] for c in comparisons],
            "fluxR7P90Fraction": [c["pooled"]["flux"]["7"]["p90Abs"] for c in comparisons],
        }
        ranges[field["field"]] = {
            "stars": field["commonStars"],
            "supportedSectorsPerEpoch": min(c["sectorsWithFiveTestStars"] for c in comparisons),
            **{metric: [min(samples), max(samples)] for metric, samples in values.items()},
        }
    assert ranges["Orion"]["stars"] == 131 and ranges["M20"]["stars"] == 16
    knowledge["BKL046"]["marsZtfRepeatability"] = {
        "archiveReplayExactReports": hashes,
        "publicInputsVerifiedFromLocalCopies": 16,
        "cleanPublicReacquisitionVerified": False,
        "outOfSectorCommonSamples": ranges,
        "nativePixInsightExecution": False,
        "scientificAcceptanceThresholdsEstablished": False,
    }
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V60", inputHeadCommit=HEAD, evidence=references)
    knowledge_bytes = encoded(knowledge)
    audits = [
        dict(axis="NOISE_FLUX/2", reviewedEvidence=[paired, sectors_record, replay_record],
             measuredDomain="Tre notti ZTF per campo, verifica fuori settore sulle stelle misurate in tutte le notti.",
             supported="Il P90 fotometrico a 7 px aggregato varia fra 1,13 e 1,67% per Orion e fra 2,81 e 3,49% per M20. Un settore Orion raggiunge 6,30%.",
             remaining="Misurare l'incertezza nel dominio fisico e confrontare con risultati nativi su dati indipendenti."),
        dict(axis="DIFFUSE_BACKGROUND/1", reviewedEvidence=[compact, gradients, replay_record],
             measuredDomain="Differenze ZTF a cavallo di epoche con iniezione di gradienti in immagini a supporto comune.",
             supported="Il rapporto completo del fondo, la sintesi e le iniezioni sono stati ricalcolati esattamente dalle copie FITS verificate.",
             remaining="Verificare il recupero dei gradienti e la conservazione del flusso diffuso nei processi nativi con casi indipendenti.")
    ]
    open_ids = {row["id"] for row in matrix["openAxes"] if row["open"]}
    for row in audits:
        axis = row["axis"]
        assert axis in open_ids
        family, = [item for item in matrix["families"] if item["family"] == axis.split("/")[0]]
        assert family["state"] == "OPEN"
        family["reviewedEvidence"].extend(p for p in row["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].extend(audits)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V24",
                  githubReadBackTip=HEAD, previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE, knowledge_bytes),
                  marsZtfSectorAndReplayEvidence=[sectors_record, replay_record])
    directory.mkdir()
    for name, value in (("conoscenza.json", knowledge_bytes), ("matrice.json", encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name, hashlib.sha256(value).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
