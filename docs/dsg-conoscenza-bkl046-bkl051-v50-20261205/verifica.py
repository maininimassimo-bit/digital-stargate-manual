"""Reconcile reproducible DeMCELS evidence and SMP27 with the open BKL-046 criteria."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "f2fe67f35b8b9f89e47c81086237ffd9e091362c"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v50-20261205/conoscenza.json"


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
    prior_k, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v49-20261205/conoscenza.json")
    prior_m, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v20-20261205/matrice.json")
    replay_ref, replay = remote("docs/project/bkl046-demcels-riproduzione-pubblica-v2-20261205/riscontro.json")
    dor_ref, dor = remote("docs/project/bkl046-30dor-demcels-formula-residui-stellari-20261205/riscontro.json")
    n11_ref, n11 = remote("docs/project/bkl046-n11-demcels-formula-residui-stellari-20261205/riscontro.json")
    alignment_ref, alignment = remote("docs/project/bkl046-smp27-demcels-asse-stis-20261205/riscontro.json")
    model_ref, model = remote("docs/project/bkl046-smp27-proiezione-stis-demcels-20261205/riscontro.json")
    transfer_ref, transfer = remote("docs/project/bkl046-smp27-trasferimento-kernel-tessere-20261205/riscontro.json")

    if (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) != (7, 25, 19, 0, 0):
        raise ValueError("Unexpected closure matrix")
    if knowledge["BKL051"]["canonicalAdmission"] or knowledge["establishedScientificClosuresByTheseRecords"]:
        raise ValueError("Unexpected admission or closure")
    if (len(replay["githubFiles"]),len(replay["publicFits"]),len(replay["exactReplayedReports"]),
            replay["existingLocalArchiveUsed"]) != (19,14,4,False):
        raise ValueError("Public replay coverage differs")
    if (sum(v["measurements"] for v in dor["tiles"].values()) != 44
            or n11["distinctStars"] != 5
            or n11["summary"]["r.t060/simple"]["equalStarMedianAbsoluteErrorDn"]
            >= n11["summary"]["r.t060/N673.t800"]["equalStarMedianAbsoluteErrorDn"]):
        raise ValueError("Continuum comparison scope differs")
    if alignment["stisDetectorPositionAngleDeg"]!=model["stisAxisEastOfNorthDeg"] or model["measuresAbsoluteDeMcelsPsf"]:
        raise ValueError("Differential model orientation or scope differs")
    kernels={}
    for row in model["rows"]:
        for fit in row["fits"]:
            if fit["optimumAtGridBoundary"]:
                raise ValueError("Kernel fit reached its grid boundary")
            kernels.setdefault(row["tile"],set()).add(fit["gaussianKernelFwhmArcsec"])
    if sorted(sorted(v) for v in kernels.values())!=[[.89,.9],[1.08]]:
        raise ValueError("Unexpected differential kernels")
    for item in transfer["summary"].values():
        if (item["cases"],item["coreAgreementWorse"],item["heldOutWingAgreementWorse"])!=(12,12,12):
            raise ValueError("Unexpected cross-tile transfer result")

    knowledge["BKL046"]["demcelsSignedResidualTransfer"].update(
        publicReplayReports=4,publicReplayFits=14,sourceArchiveNeededForReplay=False,
        stellarFormulaScope=dict(dorTileMeasurements=44,n11TileMeasurements=8,
            n11DistinctStars=5,formulaImprovementTransfersAcrossFields=False))
    knowledge["BKL046"]["smp27DifferentialKernel"]=dict(
        stisDetectorPositionAngleDeg=alignment["stisDetectorPositionAngleDeg"],
        stisObservedCrossDispersionFwhmArcsec=alignment["stisObservedCrossDispersionFwhmArcsec"],
        differentialKernelFwhmArcsecByTile={tile:sorted(v) for tile,v in kernels.items()},
        transferredKernelsWorsenCoreAndWings=True,
        measurementsFromOneObject=True,twoDimensionalPsfQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V50",inputHeadCommit=HEAD,
        evidence=[prior_k,prior_m,replay_ref,dor_ref,n11_ref,alignment_ref,model_ref,transfer_ref])
    knowledge_bytes=encoded(knowledge)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V21",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior_m,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes))
    family=next(f for f in matrix["families"] if f["family"]=="PSF_PIXEL")
    family["reviewedEvidence"].extend([alignment_ref,model_ref,transfer_ref])
    family["outstandingVerification"]="Ampliare il campione a sorgenti di emissione indipendenti, misurare la risposta bidimensionale e verificare trasferibilità, supporto ed errori fuori campione."
    matrix["evidenceByAxis"].extend([
        dict(axis="PSF_PIXEL/3",reviewedEvidence=[alignment_ref,model_ref,transfer_ref],
             measuredDomain="Una nebulosa osservata da STIS e in due tessere DeMCELS, lungo la stessa direzione.",
             supported="Il kernel differenziale locale vale 1,08 o 0,89–0,90 arcsec secondo la tessera. Il trasferimento peggiora nucleo e ali nelle dodici varianti per destinazione.",
             remaining="Misurare la PSF bidimensionale con sorgenti indipendenti, verificare la provenienza delle esposizioni e caratterizzare incertezza e ali."),
        dict(axis="DIFFUSE_BACKGROUND/3",reviewedEvidence=[dor_ref,n11_ref,replay_ref],
             measuredDomain="Ampiezze stellari su 30 Doradus e N11 e riproduzione pubblica dei residui.",
             supported="N673 riduce l’errore delle ampiezze in 30 Doradus, mentre la sottrazione semplice con r da 60 s dà l’errore minore nel campione N11. Quattro rapporti pubblici sono riprodotti byte per byte.",
             remaining="Verificare il fondo diffuso e l’effetto locale del kernel su riferimenti indipendenti e sui cubi A826 rigenerati."),
    ])
    directory.mkdir()
    for name,raw in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as out:
            out.write(raw)
        print(name,hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main()