"""Bind the PSF verification on untested ZTF nights to project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "b06a5fb725613e9fc945112a77f48d4079dc1739"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v64-20261206/conoscenza.json"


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
    prior,matrix=remote("docs/project/bkl046-matrice-chiusura-riscontri-v27-20261206/matrice.json")
    previous,knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v63-20261206/conoscenza.json")
    assert prior["sha256"]=="0f203e9ecf83d47297608ec4ac14ce55cc5d131c399e886e2b75fccf5d2e93ad"
    assert previous["sha256"]=="d3e20e6d870678739c9375ce4f6efcea1440a96e3bcc05c7fdae9054fa72fc46"
    assert matrix["latestKnowledgeReconciliation"]==previous
    folder="docs/project/bkl046-mars-ztf-notti-indipendenti-20261206"
    plan_record,plan=remote(f"{folder}/piano.json")
    acquisition_record,acquisition=remote(f"{folder}/acquisizione-v3.json")
    evidence_record,evidence=remote(f"{folder}/riscontro.json")
    assert plan_record["sha256"]=="36fd123799d56c0bdc699738fdcc2517337fc092166049e72c86053c37864cb6"
    assert acquisition_record["sha256"]=="89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
    assert evidence_record["sha256"]=="9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486"
    assert acquisition["planSha256"]==evidence["pins"]["piano.json"]==plan_record["sha256"]
    assert evidence["pins"]["acquisizione-v3.json"]==acquisition_record["sha256"]
    assert len(acquisition["inputs"])==16 and len({r["sha256"] for r in acquisition["inputs"]})==16
    assert not plan["pairSelectionUsesNewSciencePixels"] and not evidence["usesOldReferenceSciencePixels"]
    assert not evidence["nativePixInsightExecution"] and not evidence["scientificAcceptanceThresholdsEstablished"]
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    matches={(f["field"],tuple(r["filefracday"] for r in pair)) for f in plan["fields"] for pair in f["pairs"]}
    actual={(r["field"],tuple(r["referenceIds"])) for r in acquisition["completePairs"]}
    measured={(f["field"],tuple(p["referenceIds"])) for f in evidence["fields"] for p in f["pairs"]}
    assert matches==actual==measured and len(matches)==4
    evaluated=[f["statistics"] for group in evidence["fields"] for p in group["pairs"]
               for f in p.get("comparison",{}).get("folds",[]) if f["statistics"]]
    types={g["field"]:[p["state"] for p in g["pairs"]] for g in evidence["fields"]}
    assert types=={"Orion":["COMPLETE","COMPLETE"],
                   "M20":["INSUFFICIENT_SHARED_PHOTOMETRIC_SUPPORT","OUTSIDE_COMPACT_KERNEL_VARIANCE_DOMAIN"]}
    assert len(evaluated)==4 and all(
        r["trainingMoments"]["testMomentDifferenceArcsec2"]["p90Abs"]<
        min(r[k]["testMomentDifferenceArcsec2"]["p90Abs"] for k in ("unconvolved","header")) for r in evaluated)
    gains={
        radius:{name:sum(r["trainingMoments"]["flux"][radius]["p90Abs"]<r[name]["flux"][radius]["p90Abs"]
                         for r in evaluated) for name in ("unconvolved","header")} for radius in ("3","7")
    }
    assert gains=={"3":{"unconvolved":0,"header":1},"7":{"unconvolved":3,"header":2}}
    refs=[plan_record,acquisition_record,evidence_record]
    knowledge["BKL046"]["marsZtfEmpiricalPsfIndependentNights"]=dict(
        newExposures=8, publicInputs=16, pairStates=types, oldReferenceSciencePixelsUsed=False,
        kernelMomentResidualImprovedAgainstBoth=4, apertureP90ImprovementCounts=gains,
        absolutePsfQualified=False, nativePixInsightExecution=False, evidence=refs)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V64",inputHeadCommit=HEAD,
                     evidence=[prior,previous,*refs])
    knowledge_bytes=encoded(knowledge)
    audit=dict(axis="PSF_PIXEL/3",reviewedEvidence=refs,
               measuredDomain="Quattro nuove coppie ZTF senza riuso dei pixel del riferimento precedente.",
               supported="Orion: il P90 dei momenti migliora in 4/4; il P90 del flusso contro le immagini senza filtro migliora in 3/4 a raggio 7 e 0/4 a raggio 3. M20 conserva entrambi gli esiti di esclusione.",
               remaining="Qualificare PSF assoluta, supporto e incertezza fuori campione, e verificare il flusso in PixInsight/MARS.")
    assert audit["axis"] in {row["id"] for row in matrix["openAxes"] if row["open"]}
    family,=[item for item in matrix["families"] if item["family"]=="PSF_PIXEL"]
    assert family["state"]=="OPEN"
    family["reviewedEvidence"].extend(p for p in refs if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].append(audit)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V28",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes),
                  marsZtfEmpiricalKernelIndependentNights=refs)
    directory.mkdir()
    for name,value in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name,hashlib.sha256(value).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
