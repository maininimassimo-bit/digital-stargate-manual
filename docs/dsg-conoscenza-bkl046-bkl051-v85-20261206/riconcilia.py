"""Record the replicated A826 residual structure without promoting scientific criteria."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener,ProxyHandler,Request

TIP="867fd40f8d5bb0ef8f944871d7a23d8360fab106"
RAW="https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
PROJECT="docs/project/"
MATRIX=PROJECT+"bkl046-matrice-chiusura-riscontri-v46-20261206/matrice.json"
IN={
    "previous":("docs/dsg-conoscenza-bkl046-bkl051-v84-20261206/conoscenza.json",
                "48f8768596cf46de998d81427602759e57324de111bf9a7c5ea2b4a12fde2dc3"),
    "matrix":(PROJECT+"bkl046-matrice-chiusura-riscontri-v45-20261206/matrice.json",
              "af95dc3a1f412df4c854de1bdace9b3ebc71b16f4b975bec1b2007cf47fc6ec4"),
    "readback":(PROJECT+"bkl046-rilettura-dipendenze-v84-20261206/riscontro.json",
                "1ffb468ed246de35684e9a8db170567f90b91ec6c24d42d98814cb3b7f5705a5"),
    "covariance":(PROJECT+"bkl046-30dor-a826-covarianza-posa01-20261206/riscontro.json",
                  "587f38a3e3c129fb949e1e5a2b73ca7738fea19522b34052b064dda9efdb2be4"),
    "modes":(PROJECT+"bkl046-30dor-a826-modi-spettrali-posa01-20261206/riscontro.json",
             "7795a59da2e3ac4d6064a592e27e927904bfda58c0d41c4d00b4b3ee75745c8b"),
}


def pin(path,raw):
    return {"path":path,"gitBlob":sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length":len(raw),"sha256":sha256(raw).hexdigest()}


def load(item):
    path,wanted=item
    request=Request(f"{RAW}/{TIP}/{path}",headers={"User-Agent":"DigitalStarGate-knowledge-v85"})
    with build_opener(ProxyHandler({})).open(request,timeout=20) as response:
        payload=response.read(4_194_305)
    actual=pin(path,payload)
    if len(payload)>4_194_304 or actual["sha256"]!=wanted:
        raise ValueError(f"{path}: reviewed snapshot differs")
    return actual,json.loads(payload)


def encode(data):
    return (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()


def main(destination):
    with ThreadPoolExecutor(max_workers=5) as pool:
        results=dict(zip(IN,pool.map(load,IN.values()),strict=True))
    pins={key:pair[0] for key,pair in results.items()}
    knowledge,matrix,readback,cov,modes=(pair[1] for pair in results.values())
    assert knowledge["annexedClosureMatrix"]==pins["matrix"]
    assert matrix["schema"].endswith("_V45") and knowledge["schema"].endswith("_V84")
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")]==[7,25,19]
    assert all(c["open"] for c in matrix["openAxes"])
    assert matrix["criteriaPromoted"]==matrix["scientificClosures"]==knowledge["establishedScientificClosuresByTheseRecords"]==0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    assert readback["dependencies"]==readback["exactVerified"]==readback["publicSnapshotMatches"]==286
    assert modes["sourceCovarianceSha256"]==pins["covariance"]["sha256"]
    assert not (modes["independentPhysicalExposure"] or modes["scientificEquivalenceVerified"] or
                cov["scientificEquivalenceVerified"])
    names=("target25","annulus1.5-6arcsec","annulus6-10arcsec")
    empirical=modes["regions"]["linearPlaneRemoved"]
    assert [cov["regions"][key]["n"] for key in names]==[14,376,1668]
    angular={}
    for name in names:
        members=cov["regions"][name]["spatial"]["close"]
        block_results=[offset for dimension in members["deleteSpatialBlock"].values()
                       for offset in dimension.values() if offset["nDeletions"]>0]
        low=min(r["minMedian"] for r in block_results)
        high=max(r["maxMedian"] for r in block_results)
        assert high<0 and members["rawMedian"]<0
        angular[name]={
            "commonSamples":empirical[name]["n"],
            "uniformModeVarianceFraction":empirical[name]["uniformModeVarianceFraction"],
            "leadingModeVarianceFraction":empirical[name]["largestEigenvalueFraction"],
            "contrastXCorrelationAtOnePixel":members["linearPlaneRemoved"]["1"]["x"]["r"],
            "contrastYCorrelationAtOnePixel":members["linearPlaneRemoved"]["1"]["y"]["r"],
            "deleteBlockMedianSpan":[low,high],
        }
    evidence=[pins["covariance"],pins["modes"]]
    matrix["evidenceByAxis"].append(dict(
        axis="DIFFUSE_BACKGROUND/3",reviewedEvidence=evidence,
        measuredDomain="Una posa MUSE A826 di 30 Doradus, due riduzioni, cinque canali OH su griglia appaiata.",
        supported="Dopo rimozione del piano spaziale, il modo uniforme spiega circa l'86% della varianza in entrambi gli anelli. La mediana del contrasto adiacente resta negativa rimuovendo un blocco alla volta.",
        remaining="Ripetere il confronto su pose indipendenti, controllare fondo e ricampionamento e stimare la covarianza per le condizioni di interesse.",
        reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto."))
    assert any(row["id"]=="DIFFUSE_BACKGROUND/3" and row["open"] for row in matrix["openAxes"])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V46",
                  previousClosureMatrix=pins["matrix"],githubReadBackTip=TIP,
                  latestKnowledgeReconciliation=pins["previous"])
    matrix_bytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,matrix_bytes)
    knowledge["BKL046"]["publicReadbackAnonymousV84"]=dict(evidence=pins["readback"],verifiedPins=286)
    knowledge["BKL046"]["a826FirstExposureOhResidualModes"]=dict(
        evidence=evidence,regions=angular,sameObservation=True,
        independentNoiseModelQualified=False,scientificClosure=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V85",inputHeadCommit=TIP,
                     evidence=[knowledge["annexedClosureMatrix"],*pins.values()])
    destination.mkdir()
    for name,payload in (("matrice.json",matrix_bytes),("conoscenza.json",encode(knowledge))):
        with (destination/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
