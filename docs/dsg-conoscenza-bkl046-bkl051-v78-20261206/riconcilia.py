"""Reconcile real stellar coverage and the offline F06 dose readback chain."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "d5980297b48df84f5e7dab0e3257b27897449e14"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v39-20261206/matrice.json"
P = "docs/project/"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v77-20261206/conoscenza.json",
                 "9ae6fc17be31fe794abb478d7b64fe201e91365ae28a22cd3394de3797ab88bc"),
    "matrix": (P+"bkl046-matrice-chiusura-riscontri-v38-20261206/matrice.json",
               "57c53ac73f39072085ce1bc8f098a5e49b0079eb8b0fc2709ee7100f1520fb26"),
    "readback": (P+"bkl046-rilettura-dipendenze-v77-20261206/riscontro.json",
                 "a8d17cdb110a89382e6c723f0d4b89e70480bf8835c3180c1dba7c73249f34bd"),
    "stellar": (P+"bkl046-cfa-stabilita-stelle-registrazione-20261206/sintesi.json",
                "0339c875d3fc3c901f298753d3cb485d475aa1d4797f46bdc7b1be08f48596bb"),
    "m42": (P+"bkl046-cfa-m42-square-registrazione-copertura-20261206/riscontro.json",
            "571a6b862d836fc6ce31bb1d83e82df54c1bd4e7a46551a68db2a06957152e14"),
    "ic1805": (P+"bkl046-cfa-ic1805-square-registrazione-copertura-20261206/riscontro.json",
              "7abb973aaf7a9c0c6a86be2cd6711001313557e302f8feb2e69320bc9c00c4cf"),
    "doseOrder": (P+"bkl051-f06-ordine-dose-deriva-20261206/riscontro-verificato.json",
                  "5d422dba98d62b69eb8baf19afbffc39d1344846a101eafe461c525610862e23"),
    "doseTiming": (P+"bkl051-f06-tempi-coppie-dose-20261206/riscontro.json",
                   "4b98590fa871742d389acc3fe4ead6b19b50236104297e2f186ca1a03529ca0f"),
    "doseContrasts": (P+"bkl051-f06-contrasti-dose-tempi-covarianza-20261206/riscontro.json",
                      "e61a177e3cc04d51984b92d820aae2b31c79bb8c090d2e26ce5121c72ccbbc8e"),
    "doseXisf": (P+"bkl051-f06-rilettura-originali-dose-20261206/riscontro.json",
                 "66af800d772769d5ba1597f5763ec8f3036095d66b2e7ccf82a57ef2227c08f4"),
    "dosePixels": (P+"bkl051-f06-ricalcolo-pixel-dose-20261206/riscontro.json",
                   "0ee8136507b0310158d9cd18f1fa1ff7c4179c3ebe26ff39cd373b0f9ba493c0"),
}

def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v78"})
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
    results={}
    for channel,b in sorted(report["results"].items()):
        halves=[b["sensitivity"][key] for key in ("lowX","highX")]
        results[channel]={"compared":b["compared"],
                          "maxAbsoluteShiftPercentagePoints":max(h["maximumAbsoluteChangeFromFullAffinePercentagePoints"] for h in halves),
                          "signFlipsByHalf":[h["signFlipsFromFullAffine"] for h in halves]}
    return results


def main(directory):
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources=dict(zip(INPUTS,pool.map(load,INPUTS.values()),strict=True))
    pins={key:v[0] for key,v in sources.items()}
    content={key:v[1] for key,v in sources.items()}
    knowledge,matrix=content["previous"],content["matrix"]
    assert matrix["schema"]=="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V38"
    assert knowledge["annexedClosureMatrix"]==pins["matrix"]
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")]==[7,25,19]
    assert all(row["open"] for row in matrix["openAxes"])
    assert matrix["criteriaPromoted"]==matrix["scientificClosures"]==0
    assert knowledge["establishedScientificClosuresByTheseRecords"]==0
    assert knowledge["BKL051"]["canonicalAdmission"] is False
    readback=content["readback"]
    assert readback["dependencies"]==readback["exactVerified"]==readback["publicSnapshotMatches"]==218
    old_oh=knowledge["BKL046"]["museA826OhSamePoseComparison"]
    assert old_oh["actualPairedRegeneratedProductsCompared"] is False

    st,m42,ic=(content[k] for k in ("stellar","m42","ic1805"))
    assert [st[k]["poses"] for k in ("m42","ic1805")]==[15,10]
    assert [st[k]["heldSourcePoseAssociations"] for k in ("m42","ic1805")]==[360,82]
    assert st["ic1805PreviousPhotometryExactlyReproduced"]
    assert all(x["pixInsightStarted"] is False and x["scientificClosures"]==0 for x in (m42,ic))
    m,b=bands(m42),bands(ic)
    assert [m[k]["compared"] for k in "RGB"]==[23,24,23]
    assert [b[k]["compared"] for k in "RGB"]==[1,12,1]
    assert (m["G"]["signFlipsByHalf"],b["G"]["signFlipsByHalf"])==([3,9],[7,4])
    stellar=[pins[k] for k in ("stellar","m42","ic1805")]
    matrix["evidenceByAxis"].append(axis(
        "CFA_DITHER_DRIZZLE/2",stellar,
        "Due campi Bayer reali. Centri stimati con metà della copertura lungo X, stelle di verifica disgiunte e supporto identico per otto configurazioni.",
        "Gli scarti massimi nei contrasti locali sono 1,968 punti percentuali su M42 e 0,822 su IC 1805. Per IC 1805 rosso e blu hanno una sola stella comparabile.",
        "Estendere il supporto cromatico e verificare ricampionamento completo, riferimento fotometrico indipendente e comportamento nei processi nativi."))
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V39",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,mbytes)
    k46=knowledge["BKL046"]
    k46["publicReadbackAnonymousV77"]={"evidence":pins["readback"],"verifiedPins":218}
    k46["squareSpatialRegistrationCoverage"]={
        "evidence":stellar,"m42":m,"ic1805":b,"ic1805QualifiedPoses":[10,38],
        "maxGeometryShiftOverBothSplitAxesNativePixels":{k:st[k]["largestSpatialHalfSelectionShiftNativePixels"] for k in ("m42","ic1805")},
        "photometricHalfSplitAlongX":True,"nativePixInsightQualification":False,"scientificClosure":False,
    }

    chosen=("doseOrder","doseTiming","doseContrasts","doseXisf","dosePixels")
    order,timing,contrasts,xisf,pixels=(content[key] for key in chosen)
    seq=order["minimaxSecondSessionOrderUnderUnitPairNoise"]
    match,=[r for r in order["secondSessionOrderAudit"] if r["secondSessionOrder"]==seq]
    assert seq==["middle","low","high","high","low","middle"]
    assert all(x is None for x in order["quadraticDriftCompleteUnderExistingOrder"].values())
    assert open_count(match["oneFlatPairMissing"])==0 and open_count(match["twoFlatPairsMissing"])==6
    assert timing["sameTwoKnownContrastsRecoveredWithUnequalSpacing"] is True
    assert contrasts["positiveAndNegativeEffects"]["responsePairsUsed"]==12
    assert xisf["synthetic"] and (xisf["originalCount"],xisf["flatFrames"],xisf["darkFrames"])==(32,24,8)
    assert pixels["sourceFixturesSynthetic"] and pixels["allSixPointEstimatesMatchExactRationalOracle"]
    assert pixels["computedPairs"]==16 and not pixels["physicalGainQualified"] and not pixels["admissionRequested"]
    knowledge["BKL051"]["f06DoseTimeAndPixelReadback"]={
        "evidence":[pins[key] for key in chosen],
        "preferredSecondSessionOrderInNominalDesign":seq,
        "alternativeOrderOnePairMissingCases":match["oneFlatPairMissing"]["caseCount"],
        "alternativeOrderTwoPairsMissingLosesContrastCases":open_count(match["twoFlatPairsMissing"]),
        "syntheticXisfReadbackCount":xisf["originalCount"],"syntheticPixelPairsMeasured":pixels["computedPairs"],
        "physicalMonitorAndCameraAuthenticated":False,"physicalGainQualified":False,
        "frozenRosterChanged":False,"canonicalAdmission":False,"scientificClosure":False,
    }

    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V78",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],*pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


def open_count(record):
    return len(record["contrastsLostByCase"])


if __name__=="__main__":
    main(Path(sys.argv[1]))
