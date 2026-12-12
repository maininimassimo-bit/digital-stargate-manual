"""Bind reviewed sensitivity evidence to open project criteria."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "a96ee1987849678ff0e7be647899010df75981b9"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v58-20261205/conoscenza.json"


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


MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v21-20261205/matrice.json"


def main():
    old, matrix = remote(MATRIX)
    knowledge_pin, knowledge = remote(KNOWLEDGE)
    assert old["sha256"] == "3929e051eb94f2f2418e25ab3784b2c550c42ee4bb029e8577363cbfb2a59ff8"
    assert knowledge_pin["sha256"] == "354bd37a6b08ac202354f236a3c2097ca0b7beb30fa9fc4810eea904a9dd0ed3"
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"]) == (7,25,19,0,0)
    assert (knowledge["openFamilies"],knowledge["openAxes"],knowledge["openOwnerCriteria"],
            knowledge["establishedScientificClosuresByTheseRecords"]) == (7,25,19,0)

    def report(folder, name="riscontro.json"):
        return remote(f"docs/project/{folder}/{name}")

    g280, grism = report("bkl046-ngc1850-hst-g280-617-20261205","sovrapposizioni-v1.json")
    narrow, model = report("bkl046-ngc1850-muse-hbeta-residuo-stretto-20261205","riscontro-compatto.json")
    inj, cubes = report("bkl046-ngc1850-muse-hbeta-iniezione-cubi-617-20261205","riscontro-esteso.json")
    noise_pin, noise = report("bkl046-ngc1850-muse-hbeta-rumore-locale-617-20261205")
    admission, readiness = report("bkl051-f06-ingressi-abilitazione-20261205")
    assert grism["windows"]["Hbeta"]["coreDqCounts"] == {"0":6,"256":9}
    assert not any((grism["spectrumQualified"],model["independentLineFluxMeasured"],
                    cubes["lineFluxLimitQualified"],noise["fullSpatialSpectralCovarianceMeasured"],
                    readiness["admissionRequested"],knowledge["BKL051"]["canonicalAdmission"]))
    assert all(cubes["cubePins"][row["role"]] == row["inputSha256"] for row in noise["rows"])
    assert readiness["activeReservation"]["id"] == knowledge["BKL051"]["nativeReadinessReadback"]["activeOtherReservation"]

    updates = [
        dict(axis="FILTER_COLOR/4",reviewedEvidence=[g280,narrow],
             measuredDomain="Sorgente 617 di NGC 1850, due visite MUSE e un grism WFC3 G280.",
             supported="Il residuo empirico MUSE resta negativo in tutti gli adattamenti provati. Hβ nel grism giace fra tre tracce sovrapposte e pixel saturi.",
             remaining="Determinare il continuo stellare e il contributo diffuso, ottenere un riferimento indipendente utilizzabile e verificare flusso e variabilità."),
        dict(axis="NOISE_FLUX/2",reviewedEvidence=[inj,noise_pin],
             measuredDomain="Due cubi MUSE della sorgente 617. Iniezioni nei voxel e pseudorighe laterali su aperture disgiunte per griglia.",
             supported="La risposta all’iniezione è riproducibile. La dispersione laterale è compresa fra 0,91 e 2,00 volte la previsione diagonale.",
             remaining="Caratterizzare la covarianza e verificare la copertura su sorgenti e visite indipendenti prima di un limite fisico di emissione."),
        dict(axis="SATURATION_BLEND/1",reviewedEvidence=[g280],
             measuredDomain="Una posa WFC3 UVIS G280 e la sua immagine diretta F606W.",
             supported="Nel nucleo nominale Hβ 9 pixel su 15 portano DQ 256; il modello degli otto ordini proietta tre sovrapposizioni entro 3 pixel.",
             remaining="Verificare il recupero su pose e sorgenti indipendenti. La proiezione non stima i flussi contaminanti e non verifica una correzione della saturazione."),
    ]
    open_ids = {row["id"] for row in matrix["openAxes"] if row["open"]}
    for item in updates:
        assert item["axis"] in open_ids
        family, _ = item["axis"].split("/")
        record, = (r for r in matrix["families"] if r["family"] == family)
        assert record["state"] == "OPEN"
        record["reviewedEvidence"].extend(p for p in item["reviewedEvidence"] if p not in record["reviewedEvidence"])
    matrix["evidenceByAxis"].extend(updates)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V22",
                  githubReadBackTip=HEAD,previousClosureMatrix=old,latestKnowledgeReconciliation=knowledge_pin)
    matrix["additionalBkl051NativeReadinessInventory"] = admission
    raw=encoded(matrix)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main()
