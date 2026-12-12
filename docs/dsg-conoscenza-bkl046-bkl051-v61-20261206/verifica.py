"""Bind the clean public ZTF replay to the closure matrix."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "7acef1740ca459a9a19c24c42f3fea2dbbc80352"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v61-20261206/conoscenza.json"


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


def main(directory):
    prior, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v24-20261206/matrice.json")
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v60-20261206/conoscenza.json")
    assert prior["sha256"] == "8841d6012d8a86fd6667a8cda45dad13b300f73edb0c3a85a6669f982a0d25a6"
    assert previous["sha256"] == "c6dc55994a292cf5b4f8c7e01d17ed57d0a68ff3d0a23478eb284c4ce10de323"
    assert matrix["latestKnowledgeReconciliation"] == previous
    folder = "docs/project/bkl046-mars-ztf-epoche-riproduzione-pubblica-20261206"
    replay_record, replay = remote(f"{folder}/riscontro.json")
    inventory_record, inventory = remote(f"{folder}/acquisizioni.json")
    assert replay_record["sha256"] == "8aefcb66e2f503840ea4052d73acbdc086aa35fb90e3e08728ecf6db6cafb1a3"
    assert inventory_record["sha256"] == "0b53b4150f5f733d92e1c464445cf7e5644d2b35de99d274b29748d963bd56f5"
    assert not replay["existingScienceArchiveUsed"] and not inventory["existingScienceArchiveUsed"]
    assert not replay["originalCatalogueSelectionReplayed"] and not replay["nativePixInsightExecution"]
    assert len(replay["githubFiles"]) == 11 and len(replay["replayedReports"]) == 4
    assert len(replay["fitsVerified"]) == len(inventory["responses"]) == 16
    assert all(f["origin"] == "verified_download_cache" for f in replay["fitsVerified"])
    stats = lambda items: {r["name"]: (r["bytes"], r["sha256"]) for r in items}
    assert stats(replay["fitsVerified"]) == stats(inventory["responses"])
    ztf = knowledge["BKL046"]["marsZtfRepeatability"]
    assert ztf["archiveReplayExactReports"] == {r["report"]: r["sha256"] for r in replay["replayedReports"]}
    assert not ztf["cleanPublicReacquisitionVerified"]
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) == (7, 25, 19, 0, 0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    ztf.update(cleanPublicReacquisitionVerified=True, publicDownloadInputs=16, githubBlobInputs=11,
               publicEvidence=[replay_record, inventory_record])
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V61", inputHeadCommit=HEAD,
                     evidence=[prior, previous, replay_record, inventory_record])
    knowledge_bytes = encoded(knowledge)
    audits = [
        dict(axis="NOISE_FLUX/2", reviewedEvidence=[replay_record, inventory_record],
             measuredDomain="Ripetibilità stellare ZTF da ingressi pubblici riscaricati con verifica di integrità.",
             supported="Il rapporto fotometrico riprodotto è identico su sedici FITS riscaricati da IRSA.",
             remaining="Verificare il dominio fisico e l'incertezza su acquisizioni e processi nativi indipendenti."),
        dict(axis="DIFFUSE_BACKGROUND/1", reviewedEvidence=[replay_record, inventory_record],
             measuredDomain="Fondo ZTF tra epoche e iniezione di gradienti da immagini pubbliche riscaricate.",
             supported="Il fondo completo, la sintesi e le iniezioni sono stati ricalcolati con le impronte già pubblicate.",
             remaining="Verificare la conservazione del flusso diffuso nei processi nativi su dati indipendenti.")
    ]
    open_ids = {row["id"] for row in matrix["openAxes"] if row["open"]}
    for row in audits:
        axis = row["axis"]
        assert axis in open_ids
        family, = [item for item in matrix["families"] if item["family"] == axis.split("/")[0]]
        assert family["state"] == "OPEN"
        family["reviewedEvidence"].extend(p for p in row["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].extend(audits)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V25",
                  githubReadBackTip=HEAD, previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE, knowledge_bytes),
                  marsZtfPublicDownloadEvidence=[replay_record, inventory_record])
    directory.mkdir()
    for name, value in (("conoscenza.json", knowledge_bytes), ("matrice.json", encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name, hashlib.sha256(value).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
