"""Reconcile native detector controls and BKL-051 historical covariance evidence."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"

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




HEAD = "11cec59b4d272293fba047d4b8a3341ed7042345"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v75-20261206/conoscenza.json"
MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v37-20261206/matrice.json"
P = "docs/project/"
NEW = {
    "smp31control": ("bkl046-demcels-smp31-controllo-590s-20261206/sintesi.json",
                     "7ddd5fa5f7a50f27fa1ccf8d96bcafd8b775484b725096057dfcbfdab1c7bb2a"),
    "smp31raw": ("bkl046-demcels-smp31-segnale-raw-20261206/riscontro-originali.json",
                 "1b38e71024955e4bf338fceb2f7c2c0a8cb70844693c4f33018b5c7ce1590222"),
    "smp31rawCross": ("bkl046-demcels-smp31-segnale-raw-20261206/confronto.json",
                      "901b5ad039403e2b007e2178cd0014187c5fa1d5eee9c2382a5ffc63698384e6"),
    "smp34control": ("bkl046-demcels-smp34-controllo-recupero-20261206/sintesi-016.json",
                     "7d7f62a26226d5c6743ccb9ed7ea2a6197ea2e48f1c31e120863668201c8e5b2"),
    "axes": ("bkl051-f06-rumore-componenti-assi-20261206/riscontro.json",
             "80d218df02c905bb1bcdea41118c1d153b251f913cdca9d8d163746f43f1b2e0"),
    "covariance": ("bkl051-f06-rumore-correlazioni-locali-20261206/sintesi.json",
                   "7b5ea1f29bff3d64600343244f8c23ed6cbeb8fd985f55bd4488b196a9d673a8"),
    "darks": ("bkl051-f06-dark-flat-correlazioni-locali-20261206/riscontro.json",
              "5dc06829061ec3e1040638bd6c9827b02b9d7890a77087bc50b027ecd418e9e1"),
    "dose": ("bkl051-f06-proposta-dose-covarianza-20261206/riscontro.json",
             "db9abd6520f4dd7a49f852b3aa60d73f4b8ff980602a85f825b3d6dd914d1da1"),
    "readback": ("bkl046-rilettura-dipendenze-v75-20261206/riscontro.json",
                 "4b6a7802eae79fee6fdea9639500a8b6a3132ce44cd65cd8faf247d36fc346b3"),
}


def control_group(values):
    result, = [g for g in values["groups"] if g["domain"] == "commonPSF" and g["radiusArcsec"] == 2.5]
    return result


def main(directory):
    previous, knowledge = remote(PRIOR, "12e7c8e2ab598a323c6ea38b8f34b8ff97eeb02086f958f543c8504c9801c74f")
    old_matrix, matrix = remote(knowledge["annexedClosureMatrix"]["path"],
                                "b241ccd4fca7f4d1d86e8f95a5d4d4c6a93ce091ed0996321422f265c2fc26fa")
    assert old_matrix == knowledge["annexedClosureMatrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V36"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7, 25, 19, 0, 0)
    assert all(row["open"] for row in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {n:remote(P+path, digest) for n,(path,digest) in NEW.items()}
    at = {n:r[0] for n,r in data.items()}
    v = {n:r[1] for n,r in data.items()}

    smp31 = control_group(v["smp31control"])
    smp34 = control_group(v["smp34control"])
    assert (smp31["commonEligible"], smp31["base"]["within5pct"]) == (48,27)
    assert (smp34["compared"],smp34["distinctLongWithMeasurements"],smp34["base"]["within5pct"]) == (64,5,41)
    assert v["smp34control"]["qualifiedPairs"] == 8
    assert sum(r["base"]["within5pct"]==0 for r in smp34["longExposures"]) == 2
    raw = {r["exp"]:r for r in v["smp31raw"]["observed"]}
    c590 = raw[809856]["rawAmplifiers"]["B"]["apertures"][-1]
    c800 = raw[809850]["rawAmplifiers"]["B"]["apertures"][-1]
    threshold = raw[809856]["rawAmplifiers"]["B"]["threshold"]
    assert (c590["rawPeak"],threshold,c590["atOrAboveRawThreshold"]) == (42979,44935,0)
    assert (c800["atOrAboveRawThreshold"],c800["rawAtOrAboveAndDq3or4"]) == (14,14)
    assert v["smp31rawCross"]["reportBasedOnOriginalsSha256"]==at["smp31raw"]["sha256"]
    assert all(row["pixelsIdentical"] == 8955360 for row in v["smp31rawCross"]["observed"])

    matrix["evidenceByAxis"].extend([
        axis("SATURATION_BLEND/1",[at[n] for n in ("smp31raw","smp31rawCross","smp31control","smp34control")],
             "Tre originali DECam raw S1 e controlli mascherati su due nebulose N662.",
             "SMP31 590,7 s sotto soglia in ADU grezzi. Nel controllo rientrano 27/48 configurazioni SMP31 e 41/64 SMP34 a PSF comune e raggio 2,5 arcsec.",
             "Verificare linearità, trasferimento a dati effettivamente saturi e provenienza esatta dei mosaici."),
        axis("NOISE_FLUX/2",[at[n] for n in ("smp31control","smp34control","smp31raw")],
             "Flussi relativi ricostruiti su pixel misurati prima della mascheratura.",
             "SMP34 mostra errore assoluto mediano 3,41% a PSF comune. In due pose nessuna configurazione rientra entro il 5%.",
             "Misurare le incertezze fuori campione e la scala assoluta, e qualificare la pipeline nativa."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V37",
                  previousClosureMatrix=old_matrix,githubReadBackTip=HEAD,latestKnowledgeReconciliation=previous)
    mbytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,mbytes)
    k46=knowledge["BKL046"]
    k46["demcelsIndependentMaskedRecoveryControls"]={
        "evidence":[at[n] for n in ("smp31raw","smp31rawCross","smp31control","smp34control")],
        "smp31RawPeakADU":c590["rawPeak"],"smp31RawHeadroomADU":threshold-c590["rawPeak"],
        "smp31CommonPsfWithin5pct":[27,48],"smp34CommonPsfWithin5pct":[41,64],
        "smp34IndependentLongFramesObserved":5,"smp34LongFramesWithAllConfigurationsOutside5pct":2,
        "sameExposureReusedAcrossCases":True,"absoluteLinearityQualified":False,
        "actualSaturatedCoreRecovered":False,"scientificClosure":False,
    }
    receipt=v["readback"]
    assert receipt["dependencies"]==receipt["exactVerified"]==receipt["publicSnapshotMatches"]==200
    k46["publicReadbackAnonymousV75"]={"evidence":at["readback"],"verifiedPins":200}

    ax,cv,dk,ds=[v[key] for key in ("axes","covariance","darks","dose")]
    assert len(ax["flatFileSha256"])==56 and ax["pairCount"]==cv["pairCount"]==28
    assert dk["verifiedDarkFrames"]==20 and dk["septemberFlatPairs"]==8 and dk["assignmentsPerFilter"]==15
    results=[r["byLag"]["0,1"] for f in dk["filters"] for r in f["flatComparisons"]]
    assert len(results)==8 and all(r["flatCovarianceADU2"]>0 and max(r["projectedDarkMinMaxADU2"])<0 for r in results)
    assert ds["sourceFixturesSynthetic"] and len(ds["rejections"])==9
    assert not (ax["canonicalAdmission"] or ds["admissionRequested"] or ds["physicalGainQualified"])
    k51=knowledge["BKL051"]
    k51["f06HistoricalCovarianceAndDoseProtocol"]={
        "evidence":[at[n] for n in ("axes","covariance","darks","dose")],
        "historicalFlatPairs":ax["pairCount"],"durationMatchedDarkFrames":dk["verifiedDarkFrames"],
        "positiveHorizontalLagOneExcessRange":cv["allLagExcessRange"]["0,1"],
        "oppositeSignDarkContributionInSeptemberComparisons":len(results),
        "doseProtocolFixtureRejections":len(ds["rejections"]),
        "doseProtocolQualifiedWithHardware":False,"physicalGainQualified":False,"canonicalAdmission":False,
    }
    recovery=k51["f06HistoricalByteReconstruction"]
    assert (recovery["stagedObjects"],recovery["missingObjects"])==(2725,24)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V76",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],previous,*at.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,hashlib.sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))