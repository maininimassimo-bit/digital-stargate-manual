"""Reconcile the archived spectroscopy, reduction sizing and calibration evidence."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="1c768818ad0127d499417e0c7827aa4d1b28e8b8"
DOC="docs/project/"
MATRIX=DOC+"bkl046-matrice-chiusura-riscontri-v33-20261206/matrice.json"
PRIOR="docs/dsg-conoscenza-bkl046-bkl051-v71-20261206/conoscenza.json"
SOURCES={
    "wfi": ("bkl046-ngc1850-wfi-linearita-20261206/riscontro.json","e949a58af4336f67776ecf03934fbce874634bb32882d175406ee4fd451a31e3"),
    "flames": ("bkl046-ngc1850-flames-allocazioni-residue-20261206/riscontro.json","3b358320516ecdfdfd65aa9593c0ddad50c35052f27ce6bb36feb96d7a5a700e"),
    "slit": ("bkl046-ngc1850-uves-fenditura-114-20261206/riscontro.json","97e71e5134d3dfc4a8a355e05d82ebb37a679e01b3fcc4d00f2868a3c9e323dd"),
    "memory": ("bkl046-a826-scipost-griglia-memoria-20261206/riscontro.json","31fd7bd969b5c601a8c25029dc446c79bcb3b317e0284ff01b814771c0e77b91"),
    "welford": ("bkl051-serie00-01-welford-ordine-rq-20261206/riscontro.json","77687f8a4425b46a2162262523298c6e6c559f02e331f86acb95707bca1ed34e"),
    "share": ("bkl051-serie00-01-welford-ordine-rq-20261206/ricerca-condivisioni-blu06.json","a5837f42070234ad7634af8ca3d617f3abb8716b222c697a8c48efd548e7ae9d"),
    "git": ("bkl051-f06-ricerca-residui-oggetti-git-20261206/riscontro.json","bb8dd8358c7674809adb1aa443842210a7069f3f42eea41ab92cf99b2651ad07"),
    "public": ("bkl046-rilettura-dipendenze-v69-v71-20261206/riproduzione.json","be1ea2d879db696e80f7fe3e93f1ed2e404bcefae963205d98891b7faab1c3bc"),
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
    previous,knowledge=remote(PRIOR,"fb4990b5aaa4b696670dad2596a674fe6fd0afd370d078c25d8a8efb34fabdd8")
    matrix_pin,matrix=remote(knowledge["annexedClosureMatrix"]["path"],
                             "f46b241107ef330ebc9dacfe18b3c2374730de3f38062c70ce2f725bde0e65d6")
    assert matrix_pin==knowledge["annexedClosureMatrix"]
    assert matrix["schema"]=="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V32"
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"],matrix["scientificClosures"])==(7,25,19,0,0)
    assert all(r["open"] for r in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"]==0 and not knowledge["BKL051"]["canonicalAdmission"]
    data={name:remote(DOC+path,digest) for name,(path,digest) in SOURCES.items()}
    at={name:pair[0] for name,pair in data.items()}
    value={name:pair[1] for name,pair in data.items()}
    w,f,s,m=value["wfi"],value["flames"],value["slit"],value["memory"]
    assert (w["allRawRows"],w["calibrationRows"],w["healthMatchedTypes"])==(2239,1492,["BIAS"])
    assert not w["detectorResponseLinearityIdentified"] and not w["absoluteHalphaFluxQualified"]
    assert (f["directUvesTables"],f["giraffeCompanionTables"],f["actualNominalUvesRows"],
            f["nominalSourceIntersections"],f["futurePublicMetadataRows"])==(21,21,95,0,6)
    assert not f["independentSourceSpectrumQualified"] and not s["independentSpectrumQualified"]
    assert s["summary"]["red"]["positiveMarginCount"]==s["summary"]["blue"]["positiveMarginCount"]==8
    assert len(m["poses"])==4 and not m["measuredResidentMemory"]
    budgets=[c["scenarioExplicitAllocatedPayloadGiB"] for pose in m["poses"] for c in pose["assumedGridIndexScenarios"]]
    assert 14.27<min(budgets)<14.30 and 15.69<max(budgets)<15.70
    matrix["evidenceByAxis"].extend([
        axis("FILTER_COLOR/4",[at["flames"],at["slit"]],
             "Sorgente 617 NGC 1850, osservazioni UVES con fibre e fenditure di due programmi.",
             "Le 21 allocazioni UVES dirette e gli otto record per braccio del programma in fenditura escludono un'intersezione nominale.",
             "Reperire uno spettro indipendente della sorgente. Verificare le tre nuove coppie FLAMES quando i FITS saranno pubblici."),
        axis("NOISE_FLUX/2",[at["wfi"]],"Quattro pose WFI e metadati delle calibrazioni tra settembre e ottobre 2002.",
             "La misura di guadagno resta riproducibile. Le flat contemporanee lasciano confusa la risposta con la variazione dell'illuminazione.",
             "Misurare linearità, flusso assoluto, dipendenza dal fondo e recupero su dati indipendenti."),
        axis("DIFFUSE_BACKGROUND/3",[at["memory"]],"Riduzione MUSE A826 con le geometrie storiche come scenario di capacità.",
             "Valutati 14,28–15,69 GiB di allocazioni esplicite sotto ipotesi dichiarate.",
             "Leggere la telemetria di tutte le pose e confrontare i cinque cubi con le sistematiche LSF e di ricampionamento."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V33",previousClosureMatrix=matrix_pin,
                  githubReadBackTip=HEAD,latestKnowledgeReconciliation=previous)
    mbytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,mbytes)
    k46=knowledge["BKL046"]
    k46["ngc1850VerifiedUvesExclusions"]=dict(evidence=[at["flames"],at["slit"]],directFibreTables=21,
                                            nominalUvesRows=95,slitHeaderRecords=16,
                                            futureFlamesPublicMetadataRows=6,independentSpectrumQualified=False)
    k46["ngc1850WfiLinearityIdentifiability"]=dict(evidence=at["wfi"],archiveRawRows=2239,
                                                 healthBiasRows=16,identifiedPhysicalLinearity=False)
    k46["a826ResamplingStorageScenario"]=dict(evidence=at["memory"],explicitAllocationGiBRange=[min(budgets),max(budgets)],
                                              conditionalOnHistoricalGeometry=True,newRunMemoryMeasured=False)
    j,h,g,p=value["welford"],value["share"],value["git"],value["public"]
    assert (j["sourceFrames"],j["reconstructedPayloadValues"])==(20,23777280)
    exact=sum(row["binary64Comparison"]["reciprocal"]["documentedMetricsIdentical"] for row in j["series"])
    assert exact==8 and not j["historicalCompleteXisfRecovered"]
    assert (h["searchedRoots"],h["readDiagnostics"],h["newExactObjects"],h["remainingObjects"])==(17,2,0,25)
    assert sum(r["exit"]=="TIMEOUT_PARTIAL_OUTPUT" for r in h["byRoot"])==2
    assert g["gitObjectCounts"]["blob"]==10891 and g["newExactMatches"]==0 and not g["nativeReplay"]
    assert (p["rootDocuments"],p["independentlyDiscoveredPins"],p["dependenciesVerified"])==(6,173,173)
    k46["publicReadbackAnonymousV69ToV71"]=dict(evidence=at["public"],sixRootDocuments=True,verifiedPins=173)
    k51=knowledge["BKL051"]
    k51["historicalNumericMapReproduction"].update(
        earlyHistoricalReviewOrderEvidence=at["welford"],earlyRecreatedPayloadValues=j["reconstructedPayloadValues"],
        earlyDocumentedMaximumMetricsExactlyReproduced=exact,earlyNativeMapsAvailable=False)
    k51["f06HistoricalByteReconstruction"].update(
        additionalSearches=[at["git"],at["share"]],exactGitBlobMatches=0,
        shareRootsWithIncompleteSearch=2,missingObjects=25)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V72",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],previous,*at.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,hashlib.sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
