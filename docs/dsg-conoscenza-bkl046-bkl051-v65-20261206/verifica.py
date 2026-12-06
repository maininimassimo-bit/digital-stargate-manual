"""Bind the M20 support and kernel test to project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "917be74f061df1d1732ea27d8bca9f342ef0d597"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v65-20261206/conoscenza.json"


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
    prior,matrix=remote("docs/project/bkl046-matrice-chiusura-riscontri-v28-20261206/matrice.json")
    previous,knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v64-20261206/conoscenza.json")
    assert prior["sha256"]=="a714f99eb3290db6a19abd59cb98930386c5bcb28cdac4d8b67ae11ea2f38c0b"
    assert previous["sha256"]=="75bec9f04a10c422f7357bd8da058c8f37a91e4f74f49b24490544782f4d6cd6"
    assert matrix["latestKnowledgeReconciliation"]==previous
    coverage_record,coverage=remote("docs/project/bkl046-mars-ztf-m20-copertura-1800-20261206/riscontro.json")
    kernel_record,kernel=remote("docs/project/bkl046-mars-ztf-m20-kernel-esteso-20261206/riscontro.json")
    assert coverage_record["sha256"]=="279331b0f3d271ad9eb5a8d2ec51d94fc10eeffb9c653868155792d621fd66a5"
    assert kernel_record["sha256"]=="7321a65014d7305ccb6fdd301f33788dbcfe2cbc48e443b2ed003eded630c9c3"
    assert kernel["sourcePins"]["riscontro.json"]==coverage_record["sha256"]
    assert not coverage["nativePixInsightExecution"] and not kernel["nativePixInsightExecution"]
    assert not coverage["independentNewExposures"] and not kernel["independentNewExposures"]
    assert len(coverage["pairs"])==len(kernel["pairs"])==2 and kernel["guardRadiusPixels"]==2
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"] and not knowledge["BKL051"]["canonicalAdmission"]
    limits=[]
    for wide,extended in zip(coverage["pairs"],kernel["pairs"],strict=True):
        assert wide["referenceIds"]==extended["referenceIds"]
        assert wide["pixelOverlap"]==extended["pixelOverlap"]
        assert all(r["wcsMaxErrorPixels"]<1e-3 and r["matchedScienceAndMaskPixels"]>970000 for r in wide["pixelOverlap"])
        result=extended["wideFootprint"]
        assert result["state"]=="INSUFFICIENT_SHARED_PHOTOMETRIC_SUPPORT"
        fractions=[f["commonPhotometricTest"] for f in result["comparison"]["folds"]]
        assert min(fractions)<5 and all(not f["statistics"] for f in result["comparison"]["folds"])
        limits.append(dict(pair=wide["referenceIds"],pairedStars1000=wide["smallFootprintPairedStars"],
                           pairedStars1800=wide["wideFootprint"]["pairedStars"],
                           radiusOneState=wide["wideFootprint"]["state"],radiusTwoState=result["state"],
                           radiusTwoTestStars=fractions))
    refs=[coverage_record,kernel_record]
    knowledge["BKL046"]["marsZtfM20CoverageAndKernelControl"]=dict(
        imagesUnchangedOnCommonSupport=True,pairs=limits,independentNewExposures=False,
        nativePixInsightExecution=False,evidence=refs)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V65",inputHeadCommit=HEAD,
                     evidence=[prior,previous,*refs])
    knowledge_bytes=encoded(knowledge)
    audit=dict(axis="PSF_PIXEL/3",reviewedEvidence=refs,
               measuredDomain="M20, sensibilità al ritaglio da 1800 arcsec e alla guardia di due pixel.",
               supported="Il ritaglio più ampio porta le coppie a 65 e 61 stelle appaiate. Con guardia 2 il supporto comune si riduce a 11 e 7 stelle, insufficiente per due metà valutabili.",
               remaining="Qualificare supporto e PSF empirica su controlli indipendenti e confrontare con l'elaborazione nativa.")
    assert audit["axis"] in {row["id"] for row in matrix["openAxes"] if row["open"]}
    family,=[item for item in matrix["families"] if item["family"]=="PSF_PIXEL"]
    assert family["state"]=="OPEN"
    family["reviewedEvidence"].extend(p for p in refs if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].append(audit)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V29",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes),
                  marsZtfM20CoverageAndKernelControl=refs)
    directory.mkdir()
    for name,value in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name,hashlib.sha256(value).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
