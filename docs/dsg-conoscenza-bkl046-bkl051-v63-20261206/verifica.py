"""Bind the empirical ZTF PSF control and aperture holdout to project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "a2ffd49a98707597455e1d44fa0cbc2c5033fab5"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v63-20261206/conoscenza.json"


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
    prior, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v26-20261206/matrice.json")
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v62-20261206/conoscenza.json")
    assert prior["sha256"] == "173c518ce61ee3c40a20b5658d2a98fc7bcd210cf4edbc63fce3ec12d02d21cb"
    assert previous["sha256"] == "29689e4e229e7dfe05e3dbcf5940922ebf6081d262297255d57db290d575a850"
    assert matrix["latestKnowledgeReconciliation"] == previous
    measure_record, measure = remote("docs/project/bkl046-mars-ztf-momenti-stellari-20261206/riscontro.json")
    holdout_record, holdout = remote("docs/project/bkl046-mars-ztf-kernel-empirico-20261206/riscontro.json")
    assert measure_record["sha256"] == "231d408c9a2f47809581bbbde2a7b2d14a9fe50809be6dba49c29d844b1a7f7b"
    assert holdout_record["sha256"] == "fb50b49495cd4a25ff7af9939ce5e1d0ee5c612d7d91a4f292aebae2a7a48343"
    assert holdout["momentReportSha256"] == measure_record["sha256"]
    assert not holdout["empiricalPsfAbsoluteQualified"] and not holdout["nativePixInsightExecution"]
    assert holdout["trainAndTestDisjointDetectorSectors"] and not holdout["independentAcquisitionReplications"]
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"]) == (7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    mismatch = sum(
        c["headerVarianceChangeArcsec2"] * c["measurements"]["radius6Signed"]["deltaP10P50P90Arcsec2"][1] < 0
        for field in measure["fields"] for c in field["controls"]
    )
    by_field = {
        field["field"]: [f["statistics"] for c in field["controls"] for f in c["folds"] if f["statistics"]]
        for field in holdout["fields"]
    }
    assert mismatch == 2 and len(by_field["Orion"]) == 6 and not by_field["M20"]
    improved = {}
    deltas = {}
    for radius in ("3","7"):
        for initial in ("unconvolved","header"):
            values = [
                s["trainingMoments"]["flux"][radius]["p90Abs"] - s[initial]["flux"][radius]["p90Abs"]
                for s in by_field["Orion"]
            ]
            improved.setdefault(radius,{})[initial] = sum(v<0 for v in values)
            deltas.setdefault(radius,{})[initial] = [min(values),max(values)]
    assert improved == {"3":{"unconvolved":2,"header":3},"7":{"unconvolved":4,"header":4}}
    assert all(
        s["trainingMoments"]["testMomentDifferenceArcsec2"]["p90Abs"]
            < min(s[k]["testMomentDifferenceArcsec2"]["p90Abs"] for k in ("unconvolved","header"))
        for s in by_field["Orion"]
    )
    knowledge["BKL046"]["marsZtfEmpiricalPsfControl"] = dict(
        directionMismatchEpochs=mismatch, orionHoldoutComparisons=6, m20HoldoutComparisons=0,
        orionMomentResidualImprovedAgainstBoth=6, fluxP90ImprovementCounts=improved,
        fluxP90ContextualDeltas=deltas, absolutePsfQualified=False, nativePixInsightExecution=False,
        evidence=[measure_record,holdout_record])
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V63",inputHeadCommit=HEAD,
                     evidence=[prior,previous,measure_record,holdout_record])
    knowledge_bytes = encoded(knowledge)
    audit = dict(axis="PSF_PIXEL/3",reviewedEvidence=[measure_record,holdout_record],
                 measuredDomain="Secondi momenti stellari e fotometria ZTF, kernel addestrato su altri settori.",
                 supported="Il P90 dei momenti migliora in tutte le sei verifiche Orion, mentre il flusso migliora in 2/6 a raggio 3 e 4/6 a raggio 7 contro il riferimento non filtrato.",
                 remaining="Qualificare la PSF di riferimento, la trasferibilità a sorgenti e notti indipendenti e il confronto con PixInsight/MARS.")
    assert audit["axis"] in {row["id"] for row in matrix["openAxes"] if row["open"]}
    family, = [item for item in matrix["families"] if item["family"] == "PSF_PIXEL"]
    assert family["state"] == "OPEN"
    family["reviewedEvidence"].extend(p for p in audit["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].append(audit)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V27",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes),
                  marsZtfEmpiricalMomentAndApertureHoldout=[measure_record,holdout_record])
    directory.mkdir()
    for name,value in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name,hashlib.sha256(value).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
