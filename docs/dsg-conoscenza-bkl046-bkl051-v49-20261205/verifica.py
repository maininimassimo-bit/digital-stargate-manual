"""Reconcile the DeMCELS comparisons with the open BKL-046 criteria."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "c8c4c4e387e8ba5b532b822c1ed2faa34fc7f827"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v49-20261205/conoscenza.json"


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


def main():
    directory = Path(sys.argv[1])
    prior_k, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v48-20261205/conoscenza.json")
    prior_m, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v19-20261205/matrice.json")
    dor_ref, dor = remote("docs/project/bkl046-30dor-demcels-residui-gaia-flusso-20261205/riscontro.json")
    n11_ref, n11 = remote("docs/project/bkl046-n11-demcels-residui-gaia-flusso-20261205/riscontro.json")
    effective, fixture = remote("docs/project/bkl046-a826-scipost-parametri-effettivi-20261205/collaudo-quattro-pose.json")

    if (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) != (7, 25, 19, 0, 0):
        raise ValueError("Unexpected closure matrix")
    if knowledge["BKL051"]["canonicalAdmission"] or knowledge["establishedScientificClosuresByTheseRecords"]:
        raise ValueError("Unexpected admission or closure")
    if (dor["distinctGaiaStars"], dor["pairedGaiaStars"], n11["distinctGaiaStars"],
            n11["negativeSlopeChoices"], n11["lowerHeldOutMaeChoices"]) != (29, 15, 5, 2, 0):
        raise ValueError("Unexpected stellar results")
    if (any(r["signedDn"] <= 0 for r in n11["signedMeasurements"])
            or not fixture["fourExposures"] or fixture["actualA826ArchiveCompared"]
            or fixture["parametersPerExposure"] != 25):
        raise ValueError("Unexpected witness scope")
    if any(v["negativeSlopeHeldOutFolds"] != v["rows"] for v in dor["tiles"].values()):
        raise ValueError("Unexpected 30 Doradus held-out slope")

    knowledge["BKL046"]["demcelsSignedResidualTransfer"] = {
        "30DoradusDistinctGaiaStars": dor["distinctGaiaStars"],
        "30DoradusSharedGaiaStars": dor["pairedGaiaStars"],
        "30DoradusTileHeldOutImprovement": {
            name: row["heldOutImprovementFraction"] for name, row in dor["tiles"].items()
        },
        "n11DistinctGaiaStars": n11["distinctGaiaStars"],
        "n11PositiveTileMeasurements": len(n11["signedMeasurements"]),
        "n11SingleTileChoices": n11["singleTilePerStarChoices"],
        "n11ChoicesImprovingHeldOutError": n11["lowerHeldOutMaeChoices"],
        "commonPhysicalPsfVerified": False,
    }
    knowledge["BKL046"]["a826EffectiveFourPoseVerifier"] = {
        "historicalParametersPerExposure": 25, "syntheticFixtureVerified": True,
        "realArchiveComparedInThisEvidence": False,
    }
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V49",
                     inputHeadCommit=HEAD, evidence=[prior_k, prior_m, dor_ref, n11_ref, effective])
    knowledge_bytes = encoded(knowledge)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V20",
                  githubReadBackTip=HEAD, previousClosureMatrix=prior_m,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE, knowledge_bytes))
    family = next(f for f in matrix["families"] if f["family"] == "PSF_PIXEL")
    family["reviewedEvidence"].extend([dor_ref, n11_ref])
    matrix["evidenceByAxis"].extend([
        {
            "axis": "PSF_PIXEL/3", "reviewedEvidence": [dor_ref, n11_ref],
            "measuredDomain": "Residui con segno in due prodotti DeMCELS per 30 Doradus e cinque stelle distinte in N11.",
            "supported": "La luminosità Gaia G migliora le previsioni fuori campione in 30 Doradus. Tutte le otto misure N11 sono positive e nessuna scelta di tessera migliora la previsione rispetto alla costante.",
            "remaining": "Misurare la PSF del prodotto sottratto e separare risposta di banda, seeing e origine dei residui su campioni indipendenti."
        },
        {
            "axis": "DIFFUSE_BACKGROUND/3", "reviewedEvidence": [effective],
            "measuredDomain": "Collaudo del verificatore sui quattro ingressi congelati e su prodotti FITS di prova.",
            "supported": "Il verificatore distingue ricevute scambiate o assenti e FITS alterati. Due esecuzioni riproducono gli stessi 25 parametri su ciascun prodotto di prova.",
            "remaining": "Leggere e confrontare i quattro archivi A826 effettivi e misurare il contributo al fondo nei cinque cubi combinati."
        },
    ])
    directory.mkdir()
    for name, raw in (("conoscenza.json", knowledge_bytes), ("matrice.json", encoded(matrix))):
        with (directory / name).open("xb") as out:
            out.write(raw)
        print(name, hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
