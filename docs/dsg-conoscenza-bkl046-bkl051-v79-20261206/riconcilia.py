"""Reconcile affine photometry, reference sensitivity and historical F06 covariance."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "916a4137dddb4cb157609035dae5a41a9ac6c078"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v40-20261206/matrice.json"
P = "docs/project/"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v78-20261206/conoscenza.json",
                 "71192b61291c65f7e5ae25e025d89af104576816d0b1fcbb30dbc05c3a4ec48f"),
    "matrix": (P+"bkl046-matrice-chiusura-riscontri-v39-20261206/matrice.json",
               "084db9e2f7640cbe9d1f1acd36130e3438f67302cf56eaf52ecdb8bd105f4b51"),
    "readback": (P+"bkl046-rilettura-dipendenze-v78-20261206/riscontro.json",
                 "f53c203ff8d2e9a9aa8941e71d012c74077a479fbc8111b5c81f7df49361e95c"),
    "polygon": (P+"bkl046-cfa-square-geometria-affine-20261206/riscontro.json",
                "93386627b9edcb00006d9cfdc0aa7e784c13efe0825333fb50d266dceceaeec6"),
    "m42": (P+"bkl046-cfa-m42-square-affine-flusso-20261206/riscontro.json",
            "ad83d4f11185c6d1704f3df527a7a7a321ae06d72b99fc8ec4b5928cf08a009f"),
    "ic1805": (P+"bkl046-cfa-ic1805-square-affine-flusso-20261206/riscontro.json",
              "59eed4a02e1f0244c3ed7677f46437a0ebcbf7e15bebb661c7bdd8fa7be24c28"),
    "gaia": (P+"bkl046-cfa-m42-square-affine-gaia-20261206/riscontro.json",
             "c1fbaa74d9089be513de444a8abe88e0ab7b54b8bab21e8c3260cbc169bd380a"),
    "response": (P+"bkl046-cfa-m42-square-risposta-gaia-affine-20261206/riscontro.json",
                 "03f428be2493fc913c9c15e749218c47e895629cbcc3000f1d57fad149c06148"),
    "color": (P+"bkl046-cfa-m42-gaia-termine-colore-20261206/riscontro.json",
              "c263a38e29f153f8a4964461b0a807e7cb66218bb1b5c2b0ba886c2e73a8e385"),
    "f06Support": (P+"bkl051-f06-sensibilita-spaziale-covarianza-20261206/riscontro.json",
                   "7cbc19e344d5d10aff0aa47d876ff5804c50a75402e130b74b0fe5b2fd7b4a05"),
    "f06Epochs": (P+"bkl051-f06-covarianza-geometria-epoche-20261206/riscontro.json",
                  "920cd441d942a7debb97f6aa37db6a2c1e89f0a7b005bf5dc8075a013c6f68a2"),
}

def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v79"})
    with build_opener(ProxyHandler({})).open(req, timeout=20) as res:
        data = res.read(1000001)
    info = pin(path, data)
    if len(data) > 1000000 or info["sha256"] != expected:
        raise ValueError(f"{path}: exact snapshot differs")
    return info, json.loads(data)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key, reviewedEvidence=evidence, measuredDomain=domain, supported=observed,
                remaining=remaining, reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto.")


def bands(report):
    return {c:{k:data[k] for k in ("compared","signFlips","maxAbsolutePixfracContrastChangePercentagePoints")}
            for c,data in sorted(report["results"].items())}


def main(directory):
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources=dict(zip(INPUTS,pool.map(load,INPUTS.values()),strict=True))
    pins={key:v[0] for key,v in sources.items()}
    content={key:v[1] for key,v in sources.items()}
    knowledge,matrix=content["previous"],content["matrix"]
    assert matrix["schema"]=="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V39"
    assert knowledge["annexedClosureMatrix"]==pins["matrix"]
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")]==[7,25,19]
    assert all(row["open"] for row in matrix["openAxes"])
    assert matrix["criteriaPromoted"]==matrix["scientificClosures"]==0
    assert knowledge["establishedScientificClosuresByTheseRecords"]==0
    assert knowledge["BKL051"]["canonicalAdmission"] is False
    readback=content["readback"]
    assert readback["dependencies"]==readback["exactVerified"]==readback["publicSnapshotMatches"]==227

    polygon,m42,ic,gaia,response,color=(content[k] for k in ("polygon","m42","ic1805","gaia","response","color"))
    assert polygon["tests"]["rationalComparisons"]==800 and not polygon["sampleValuesUsed"]
    assert m42["translationIdentityRawFluxChecks"]==48 and [bands(m42)[c]["compared"] for c in "RGB"]==[24,24,24]
    assert (ic["attemptedFrames"],ic["qualifiedFrames"])==(38,10) and [bands(ic)[c]["compared"] for c in "RGB"]==[3,13,3]
    assert all(not x["pixInsightStarted"] and x["scientificClosures"]==0 for x in (m42,ic,gaia))
    assert (gaia["results"]["commonCalibrationStars"],gaia["results"]["commonHeldStars"])==(16,21)
    assert response["nominalReproducesArchivedMetricsExactly"] and not response["physicalThroughputCalibrated"]
    effects={x:r["contrasts"]["pixfracUnderAffine"]["deltaP90AbsoluteMag"]
             for x,r in response["casesByWavelengthShiftNm"].items()}
    assert effects["0"]<0<effects["-10"] and effects["10"]>0
    tuned=color["variants"][color["primaryVariant"]]
    assert (color["calibrationStars"],color["pairedHeldStars"],tuned["heldImproved"])==(16,19,14)
    assert all(r["p90ChangeMag"]>0 and r["medianChangeMag"]<0 for r in color["variants"].values())
    affine=[pins[k] for k in ("polygon","m42","ic1805")]
    calibration=[pins[k] for k in ("gaia","response","color")]
    matrix["evidenceByAxis"].extend([
        axis("CFA_DITHER_DRIZZLE/2",affine,
             "Intersezioni Square con affine completo e valori RAW su due campi, con stelle fuori fit.",
             "Massimo cambiamento del contrasto pixfrac 0,489 punti percentuali su M42 e 0,119 su IC 1805.",
             "Qualificare il ricampionamento completo nel processo nativo e misurare la trasferibilità a camere e regioni differenti."),
        axis("FILTER_COLOR/2",calibration,
             "Flussi M42 con riferimento Gaia DR4 e risposta verde Canon 40D pubblicata. Punto zero e termine di colore stimati fuori verifica.",
             "La preferenza per pixfrac al P90 cambia in entrambi gli spostamenti di risposta provati. Sul sottoinsieme con colore, la mediana migliora e il P90 peggiora.",
             "Misurare la risposta reale di rivelatore, ottica e atmosfera e qualificare un riferimento fotometrico indipendente e il processo nativo."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V40",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,mbytes)
    k46=knowledge["BKL046"]
    k46["publicReadbackAnonymousV78"]={"evidence":pins["readback"],"verifiedPins":227}
    k46["squareFullAffineAndGaiaColorHoldout"]={
        "evidence":[*affine,*calibration],"m42":bands(m42),"ic1805":bands(ic),
        "gaiaPhotometricCalibrationStars":16,"gaiaHeldStars":21,"gaiaHeldStarsWithColor":19,
        "affinePixfracDeltaP90ByResponseShiftNmMag":effects,
        "primaryColorFitDeltaMedianMag":tuned["medianChangeMag"],"primaryColorFitDeltaP90Mag":tuned["p90ChangeMag"],
        "physicalThroughputCalibrated":False,"nativePixInsightQualification":False,"scientificClosure":False,
    }

    support,epochs=(content[k] for k in ("f06Support","f06Epochs"))
    assert (support["flatFrames"],support["darkFrames"],support["darkAssignmentsPerFilter"])==(16,20,15)
    assert epochs["flatFrames"]==56 and not epochs["darkSubtractionApplied"]
    cases=[r for group in support["filters"] for r in group["cases"]]
    def signs(lag,sign):
        return sum(c["lag"][lag]["grid"][g]["leaveOne"]["correctedSigns"][sign]
                   for c in cases for g in ("4","8"))
    assert signs("0,1","positive")==signs("0,2","negative")==9600
    green,=[r for r in epochs["filters"] if r["filter"]=="Green"]
    vertical={g:green["result"]["1,0"][g]["afterRemovingTileAxisTerms"]["sameDetectorPositionCorrelationOfSessionMeans"]
              for g in ("4","8")}
    assert vertical["4"]>0 and vertical["8"]<0
    knowledge["BKL051"]["f06HistoricalCovarianceSpatialSupport"]={
        "evidence":[pins["f06Support"],pins["f06Epochs"]],
        "leaveOneRegionPositiveFirstHorizontal":9600,"leaveOneRegionNegativeSecondHorizontal":9600,
        "differentHistoricalFlatsAcrossTwoEpochs":56,"greenVerticalCorrelationByGridSide":vertical,
        "fixedDetectorCovarianceMapQualified":False,"physicalGainQualified":False,
        "canonicalAdmission":False,"scientificClosure":False,
    }

    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V79",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],*pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
