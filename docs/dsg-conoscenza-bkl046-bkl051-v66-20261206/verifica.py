"""Bind the M20 annular sky and catalog PSF controls to project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "c2bab7a10c64c0622a53061a65d565c29418519d"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v66-20261206/conoscenza.json"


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
    prior,matrix=remote("docs/project/bkl046-matrice-chiusura-riscontri-v29-20261206/matrice.json")
    previous,knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v65-20261206/conoscenza.json")
    assert prior["sha256"]=="bc46d7bc6de733f887e1f2491e9a3375e950e0102532fb952282025b0f94c124"
    assert previous["sha256"]=="f2ee423b695c86c83e2ef040d16a047d4523e3baa7c1c374e014b8fcf9f8b2e5"
    assert matrix["latestKnowledgeReconciliation"]==previous
    mask_ref,masks=remote("docs/project/bkl046-mars-ztf-m20-flag-supporto-20261206/riscontro.json")
    annulus_ref,annuli=remote("docs/project/bkl046-mars-ztf-m20-anelli-estesi-20261206/riscontro.json")
    download_ref,downloads=remote("docs/project/bkl046-mars-ztf-m20-cataloghi-psf-20261206/acquisizione.json")
    catalog_ref,catalog=remote("docs/project/bkl046-mars-ztf-m20-cataloghi-psf-20261206/riscontro.json")
    assert mask_ref["sha256"]=="e59eb117923212423f63e56d26bc6c4eb80922bfbc8bd6ebe575dda79816b3bd"
    assert annulus_ref["sha256"]=="0e8c34f69c9c5d95021955d4ca9da996713bf372db6aec7b5a3549ba685d8634"
    assert catalog_ref["sha256"]=="8148a5c881fed26de1fcccfe1afbcea0ac07d623e90fed41c36d9ca4dfa91da9"
    assert annuli["sourcePins"]["attribution"]==mask_ref["sha256"]
    assert catalog["sourcePins"]["acquisizione.json"]==download_ref["sha256"]
    assert len(downloads["inputs"])==4 and len({d["sha256"] for d in downloads["inputs"]})==4
    assert masks["baselineMaskAndAcceptanceUnchanged"] and annuli["originalMaskFlagsRetained"]
    assert annuli["minimumSkyFraction"]==.75 and not annuli["newExposures"]
    assert catalog["sharedImagesWithApertureTests"] and not catalog["colourTermApplied"]
    assert not any(v["nativePixInsightExecution"] for v in (masks,annuli,catalog))
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"] and not knowledge["BKL051"]["canonicalAdmission"]
    measurements=[]
    for i,control in enumerate(catalog["pairs"]):
        attributed=masks["pairs"][i]
        assert control["exposures"]==attributed["referenceIds"]
        guard=attributed["wideFootprint"]["results"][1]
        assert guard["guardPixels"]==2
        assert guard["counts"]["SKY_SUPPORT"]==54 and guard["skyBitsAmongSkyFailures"]["1"]==54
        assert not guard["apertureBitsAmongApertureFailures"]
        supports={}
        for variant in annuli["variants"]:
            new=variant["pairs"][i]
            assert new["referenceIds"]==control["exposures"]
            folds=new["wideFootprint"]["comparison"]["folds"]
            assert all(not f["statistics"] for f in folds)
            supports["-".join(map(str,variant["annulusPixels"]))]=[f["commonPhotometricTest"] for f in folds]
        sample=control["summary"]["apertureOutsideGuarded"]
        assert len(sample["folds"])==2 and all(r["ntest"]>=5 for r in sample["folds"])
        measurements.append(dict(exposures=control["exposures"],skyExclusionsGuardTwo=54,
            sourceDetectionBitOnePresent=54,extendedAnnulusTestCounts=supports,catalogMatchesOutsideGuard=sample["stars"],
            catalogZeroPointP90Mag=[r["zeropointOnly"]["p90Abs"] for r in sample["folds"]],
            catalogOtherSectorsP90Mag=[r["fittedScalar"]["p90Abs"] for r in sample["folds"]]))
    assert [r["catalogMatchesOutsideGuard"] for r in measurements]==[39,50]
    refs=[mask_ref,annulus_ref,download_ref,catalog_ref]
    knowledge["BKL046"]["marsZtfM20SkySupportAndCatalogControl"]=dict(
        measurements=measurements,alternativeCatalogUsesSameExposures=True,maskUnchanged=True,
        nativePixInsightExecution=False,evidence=refs)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V66",inputHeadCommit=HEAD,
                     evidence=[prior,previous,*refs])
    knowledge_bytes=encoded(knowledge)
    audits=[
        dict(axis="DIFFUSE_BACKGROUND/1",reviewedEvidence=[mask_ref,annulus_ref],
             measuredDomain="Anelli di fondo M20 con soglia 75% e tutte le sorgenti mascherate.",
             supported="Il bit SExtractor compare in tutte le 108 esclusioni per fondo con guardia 2. Gli anelli estesi riducono ancora il supporto.",
             remaining="Verificare il fondo e la conservazione del flusso diffuso nei processi nativi con casi esterni al campione."),
        dict(axis="PSF_PIXEL/3",reviewedEvidence=[download_ref,catalog_ref],
             measuredDomain="Fotometria PSF di catalogo sulle stesse esposizioni M20 e verifica su settori esclusi.",
             supported="Il catalogo consente la misura di 39 e 50 stelle escluse dal confronto d'apertura con guardia 2. La correzione scalare migliora solo nella seconda coppia.",
             remaining="Qualificare PSF assoluta e confronto nativo con casi ripetuti in altre notti e strumentazioni.")
    ]
    open_ids={r["id"] for r in matrix["openAxes"] if r["open"]}
    for audit in audits:
        axis=audit["axis"]
        assert axis in open_ids
        family,=[item for item in matrix["families"] if item["family"]==axis.split("/")[0]]
        assert family["state"]=="OPEN"
        family["reviewedEvidence"].extend(p for p in audit["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].extend(audits)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V30",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes),
                  marsZtfM20SkyMasksAnnuliAndCatalogs=refs)
    directory.mkdir()
    for name,value in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name,hashlib.sha256(value).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
