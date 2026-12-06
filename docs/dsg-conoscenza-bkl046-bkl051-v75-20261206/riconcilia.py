"""Reconcile controlled saturation experiments and observed long wings."""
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



HEAD = "f29f29b2ebf48ae6cdcb3eb8b217c55efdd84291"
MATRIX = "docs/project/bkl046-matrice-chiusura-riscontri-v36-20261206/matrice.json"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v74-20261206/conoscenza.json"
PROJ = "docs/project/bkl046-"
ARCH = "docs/architecture/bkl046-evidenze-native-20261201/demcels-"
NEW = {
    "mask": (PROJ + "demcels-nebulose-controlli-saturazione-20261206/sintesi-verificata.json",
             "fbd1cf1337100a71ff1c921f6e41af0b757eb81b227e36aa3abb5600a8260c6b"),
    "control": (PROJ + "demcels-smp34-smp71-fotometria-n662-20261206/sintesi-ampliata.json",
                "29c5225dc4e3dbd93afd058c33a06408efb3da9dad44f66753d7cba65159a83a"),
    "psf": (PROJ + "demcels-smp31-recupero-psf-comune-20261206/sintesi.json",
            "d512baabc82937664af470657dd683215642625c40a072f7f7ae5b61d64d1639"),
    "scale": (ARCH + "smp31-calibrazione-pose-lunghe-20261206/sintesi.json",
              "c8df8af159a801678ffe61ed9728357afc1888040b2c47ceeea77e9b8bee4e9d"),
    "wings": (ARCH + "smp31-ali-native-20261206/sintesi.json",
              "98a067b4f0c65da56efffa764ac5743da3c3fc2ea8a9904d53aa08d46a4baae1"),
    "shift": (ARCH + "smp31-scala-allineamento-stelle-20261206/sintesi.json",
              "198941babe22b78905a9c1a1f8ebe09aa9d24d7ee3ac7f339467293461557160"),
    "readback": (PROJ + "rilettura-dipendenze-v74-20261206/riscontro.json",
                 "edf25e17aefd83d93b41c8d555c3139fdbf0175157fd635895c1004f03fd51c7"),
}


def main(directory):
    previous, knowledge = remote(PRIOR, "c5ce9fa5d44d12d364bdc162dbebd9fad861f1e67f8a3bb797695d984148d340")
    old_matrix, matrix = remote(knowledge["annexedClosureMatrix"]["path"],
                                "f94436065304bc35db9e2de95cb363276ae3d0c5dc6b46c10651341fc88a7ea8")
    assert old_matrix == knowledge["annexedClosureMatrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V35"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7, 25, 19, 0, 0)
    assert all(row["open"] for row in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {name: remote(path, digest) for name, (path, digest) in NEW.items()}
    at = {key: pair[0] for key, pair in data.items()}
    v = {key: pair[1] for key, pair in data.items()}
    mask = v["mask"]
    assert (mask["examinedDetectorOccurrences"], mask["distinctExposureNumbers"]) == (34, 26)
    assert not mask["exactStackContributionListVerified"] and not v["control"]["absoluteFluxCalibrated"]
    common = v["psf"]
    ap, = (r for r in common["apertures"] if r["apertureRadiusArcsec"] == 2.5)
    assert ap["matchedCaseCount"] == ap["afterMatchingFixedStellarScale"]["withinFivePercent"] == 240
    assert ap["beforeMatchingFixedStellarScale"]["withinFivePercent"] == 106
    assert common["reservedAcceptedStarCases"] == 21 and not common["nativeLongRecovered"]
    scale = v["scale"]
    assert (scale["comparisonPairs"], scale["pairsWithPhotometricScale"], scale["pairsWithMeasuredPsfCovariance"],
            scale["pairsWithScaleAndPositiveBroadeningOnly"]) == (48, 47, 44, 17)
    assert not scale["nativeLongRecovered"]
    wings, = (r for r in v["wings"]["annuli"] if r["arcsec"] == [1.5, 3.5])
    assert (wings["compared"], wings["improvements"]) == (17, 16)
    shifts = v["shift"]
    shift_wing, = (r for r in shifts["annuli"] if r["arcsec"] == [1.5, 3.5])
    assert (shifts["astrometricHoldoutImproved"], shifts["compared"], shifts["exposuresCompared"]) == (17, 17, 8)
    readback = v["readback"]
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 193

    matrix["evidenceByAxis"].extend([
        axis("SATURATION_BLEND/1", [at[n] for n in ("mask", "psf", "wings")],
             "Maschere DQ su tre nebulose di controllo e trasferimento SMP31.",
             "34 occorrenze su 26 esposizioni di controllo. Le maschere lunghe applicate a pose brevi SMP31 a PSF comune danno 240/240 errori entro ±5% a 2,5 arcsec.",
             "Validare il recupero su pose lunghe indipendenti e identificare gli ingressi e i pesi esatti dei mosaici."),
        axis("PSF_PIXEL/4", [at[n] for n in ("scale", "wings", "shift")],
             "Ali osservate nelle otto esposizioni SMP31 da 800 s. 17 coppie ammissibili fissate su stelle.",
             "Errore L2 mediano da 30,53% a 21,24% con allargamento e a 20,87% con apertura più ampia e traslazione stellare.",
             "Spiegare il residuo dipendente dal raggio e qualificare un modello predittivo indipendente con incertezze."),
        axis("NOISE_FLUX/2", [at[n] for n in ("control", "scale", "shift")],
             "Fotometria relativa SMP34, SMP71 e SMP31.",
             "Scala SMP31 in 47 coppie su 48. Nelle ali il bias mediano residuo è −9,27% dopo le due correzioni.",
             "Verificare accuratezza assoluta, copertura degli intervalli e trasferimento nativo."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V36",
                  previousClosureMatrix=old_matrix, githubReadBackTip=HEAD, latestKnowledgeReconciliation=previous)
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    k46 = knowledge["BKL046"]
    k46["demcelsNativeDetectorComparison"] = {
        "evidence": [at[key] for key in ("mask", "control", "psf", "scale", "wings", "shift")],
        "controlDetectorOccurrences": mask["examinedDetectorOccurrences"],
        "controlDistinctExposureNumbers": mask["distinctExposureNumbers"],
        "controlledRecoveryAt2p5Arcsec": ap,
        "controlledRecoveryUsesArtificialMaskOnShort": True,
        "eligibleActualWingComparisons": wings["compared"],
        "actualWingMedianRelativeL2Unbroadened": wings["relativeL2MedianUnbroadened"],
        "actualWingMedianRelativeL2Broadened": wings["relativeL2MedianBroadened"],
        "actualWingMedianRelativeL2Corrected": shift_wing["apertureAndShift"]["medianRelativeL2"],
        "actualWingMedianFluxBiasCorrected": shift_wing["apertureAndShift"]["medianIntegratedBias"],
        "sharedExposuresAcrossComparisons": True, "absoluteFluxCalibrated": False,
        "stackExactInputJoinVerified": False, "nativeLongRecovered": False, "scientificClosure": False,
    }
    k46["publicReadbackAnonymousV74"] = {"evidence": at["readback"], "verifiedPins": 193}
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V75", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], previous, *at.values()])
    assert (knowledge["BKL051"]["f06HistoricalByteReconstruction"]["stagedObjects"],
            knowledge["BKL051"]["f06HistoricalByteReconstruction"]["missingObjects"]) == (2725, 24)
    directory.mkdir()
    for name, payload in (("matrice.json", mbytes), ("conoscenza.json", encode(knowledge))):
        with (directory / name).open("xb") as file:
            file.write(payload)
        print(name, hashlib.sha256(payload).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))