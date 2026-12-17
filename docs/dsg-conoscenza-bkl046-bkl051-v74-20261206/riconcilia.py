"""Reconcile DeMCELS source qualification, detector masks and BLU06 scan coverage."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "3e22d925ae5448703a49e9543634b54bfea369f9"
DOC = "docs/project/"
MATRIX = DOC + "bkl046-matrice-chiusura-riscontri-v35-20261206/matrice.json"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v73-20261206/conoscenza.json"
SOURCES = {
    "footprints": ("bkl046-demcels-nebulose-impronte-indipendenti-20261206/riscontro-locale.json",
                   "3d4c25f8b9866eb4f2238d4c7f4d59ebaafdb181f56397ae495a75e266a5dfd0"),
    "smp79": ("bkl046-demcels-nebulose-impronte-indipendenti-20261206/riscontro-smp79.json",
              "88a4bb1289dcfc65704a6ae59c97d4bc96a6952aed4b2da8dc0ac7c6fad159fd"),
    "profiles": ("bkl046-demcels-nebulose-controlli-profilo-20261206/riscontro.json",
                 "41be087c70695309bc5abbb22d06c1325788260b1c5891d21d09a8bf199b1943"),
    "projected": ("bkl046-demcels-nebulose-confronto-proiettato-20261206/sintesi.json",
                  "79fc5900dd90a9fd2bc8f26b54223cefcdc33d8ab31ceb0e9b2d83b59c6a6696"),
    "gaia": ("bkl046-demcels-nebulose-gaia-veduta-20261206/confronto.json",
             "9f1beb0386cb5c202b1f8b46d073db37ffdd8ac237b0bdf808a8c583da59cd5c"),
    "transfer": ("bkl046-demcels-n662-trasferimento-stellare-2d-20261206/riscontro-verificato.json",
                 "48caea4355f3c7e2eef694df428181241e9df55bb1eb8c65bb3eed53adb78208"),
    "background": ("bkl046-demcels-smp31-residui-maschere-20261206/riscontro-verificato.json",
                   "4f70b3109d4f353bfaa4a7610f3060ba5ce6ba7cb983d2c2b1307fca0c1b8fe1"),
    "masks": ("bkl046-demcels-smp31-pose-individuali-20261206/sintesi.json",
              "b992d38729c664981802ef35a745df7442796d644fda5c1dcf96ae8a540c6633"),
    "flux": ("bkl046-demcels-smp31-fotometria-breve-20261206/sintesi.json",
             "6bcc92b72f4bc011adf3277bef3db3f5eceaa912686cec7164ab41e3198e8300"),
    "scan": ("bkl051-f06-h-copertura-unc-esteso-20261206/copertura-finale.json",
             "5ec1fcf2ed82f1d73e2cc0041319dbe624693b4a476f18dc45748079658834a9"),
    "v73readback": ("bkl046-rilettura-dipendenze-v73-20261206/riscontro.json",
                    "6ee061b6a4d65293c9212395de436fe8cd48894c1226b0d987d6166d07b3a4a6"),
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
    previous, knowledge = remote(PRIOR, "2508aa9669b84e90c07fc3a746bfc905f0e706b25f47d0e7067480bb732e3d09")
    matrix_pin, matrix = remote(knowledge["annexedClosureMatrix"]["path"],
                                "ca7b2c7d4b03cc9e3f9c9b908f05c34bc8e7a114d1dc33a09eff52bfa2c615a5")
    assert matrix_pin == knowledge["annexedClosureMatrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V34"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7, 25, 19, 0, 0)
    assert all(row["open"] for row in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {name: remote(DOC + path, digest) for name, (path, digest) in SOURCES.items()}
    at = {name: pair[0] for name, pair in data.items()}
    values = {name: pair[1] for name, pair in data.items()}

    footprints, smp79, profiles, projected = [values[name] for name in ("footprints", "smp79", "profiles", "projected")]
    assert footprints["targets"] == 12 and footprints["candidateMetadataRows"] == 0
    assert len(smp79["products"]) == 5 and not smp79["catalogueCoordinatesInDirectImages"]
    assert profiles["targetsWithUsableProfile"] == 8
    assert (projected["totalFits"], projected["fitsAtBoundary"], projected["projectionFailures"]) == (188, 50, 6)
    assert all(row["distinctFiniteValues"] == 1 for row in projected["smp80RetainedImagePixels"])
    gaia, transfer, background, masks, flux = [values[key] for key in ("gaia", "transfer", "background", "masks", "flux")]
    assert (gaia["distinctGaiaSources"], len(transfer["groups"])) == (37, 6)
    assert all(row["allStars"]["wingRmsChange"] < 0 for row in transfer["groups"])
    assert sum(len(row["leaveOneStarOut"]) for row in transfer["groups"]) == 51
    smp31, = [row for row in background["pairs"] if row["target"] == "LMC-SMP-31"]
    core = smp31["signedResidualAndIndependentBackground"][1]
    direct = core["fixedIndependentAnnulusBackground"]
    assert .23 < smp31["fullWingRmsRelativeToPeak"][1] < .24 and .01 < direct["wingRmsRelativeToPeak"] < .011
    assert .30 < direct["coreRmsRelativeToPeak"] < .32
    counts = {row["group"]: row for row in masks["groups"]}
    assert counts["800s"]["centralSaturatedFlag3"] == counts["800s"]["detectorMeasurements"] == 8
    assert counts["800s"]["saturatedOrBleedFractionRangeByApertureRadiusArcsec"]["1"] == [1, 1]
    assert counts["30s"]["centralFlagZero"] == 6 and not masks["stackExactInputJoinVerified"]
    radius, = [row for row in flux["apertures"] if row["apertureArcsec"] == 2.5]
    assert .016 < radius["shortExposureFullRangeOverMedian"] < .017
    assert flux["heldOutMaximumAbsoluteFractionalResidual"] > .31 and not flux["absoluteFluxCalibrated"]

    axes = [
        axis("PSF_PIXEL/3", [at[n] for n in ("footprints", "smp79", "profiles", "projected")],
             "Nebulose STIS–DeMCELS con supporto effettivo controllato.",
             "Cinque prodotti STIS escludono SMP79 per puntamento. Otto profili STIS e tre ritagli costanti di SMP80 sono misurati.",
             "Reperire strutture di emissione bidimensionali indipendenti e verificare risposta e incertezza fuori campione."),
        axis("PSF_PIXEL/4", [at[n] for n in ("gaia", "transfer", "background")],
             "Sei coppie N662 e 37 stelle Gaia distinte, con kernel 2D calibrato sulle stelle.",
             "Le ali migliorano in sei coppie. Per SMP31 il fondo indipendente riduce l'RMS delle ali all'1,01%, con RMS del nucleo 30,98%.",
             "Separare gli effetti di risposta, saturazione e composizione dei mosaici a partire da maschere e pesi verificati."),
        axis("SATURATION_BLEND/1", [at["masks"], at["flux"]],
             "SMP31 nelle esposizioni candidate DECam InstCal con maschere DQ corrispondenti.",
             "Centro saturo in otto pose da 800 s. Entro 1″ ogni pixel è marcato saturo o con bleeding; sei pose brevi hanno centro pulito.",
             "Identificare gli ingressi e i pesi esatti del mosaico, quindi valutare recupero e generalizzazione su sorgenti indipendenti."),
        axis("NOISE_FLUX/2", [at["flux"]],
             "SMP31, sei pose da 30 s, cinque stelle di calibrazione e quattro stelle riservate.",
             "L'escursione relativa nella misura a 2,5″ è 1,61%. I controlli stellari conservano uno scarto massimo del 31,01%.",
             "Verificare flusso assoluto, intervalli con copertura e trasferimento alla pipeline nativa."),
    ]
    matrix["evidenceByAxis"].extend(axes)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V35",
                  previousClosureMatrix=matrix_pin, githubReadBackTip=HEAD,
                  latestKnowledgeReconciliation=previous)
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    k46 = knowledge["BKL046"]
    k46["demcelsIndependentNebularReference"] = {
        "evidence": [at[n] for n in ("footprints", "smp79", "profiles", "projected", "gaia", "transfer")],
        "footprintTargets": 12, "usableStisProfiles": 8, "Smp79MismatchedStisFits": 5,
        "distinctPairedGaiaSources": 37, "stellarKernelWingImprovementPairs": 6,
        "absoluteTwoDimensionalPsfQualified": False,
    }
    k46["smp31DetectorSaturationAndRelativeFlux"] = {
        "evidence": [at[n] for n in ("background", "masks", "flux")],
        "saturatedCentral800sPoses": 8, "shortPosesWithCentralFlagZero": 6,
        "allChecked800sPixelsWithin1ArcsecSaturatedOrBleed": True,
        "relativeFluxApertureArcsec": 2.5, "observedRelativeRange": radius["shortExposureFullRangeOverMedian"],
        "absoluteFluxCalibrated": False, "stackExactInputJoinVerified": False,
    }
    readback = values["v73readback"]
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 182
    k46["publicReadbackAnonymousV73"] = {"evidence": at["v73readback"], "verifiedPins": 182}

    scan = values["scan"]
    assert scan["hRegularFileCoverageCompleted"] and scan["readErrors"] == 0
    assert (scan["verifiedObjects"], scan["missingObjects"], scan["mappedHistoricalAliases"]) == (2725, 24, 10969)
    assert not scan["nativeReplay"] and not scan["archivesExaminedInternally"]
    k51 = knowledge["BKL051"]
    recovery = k51["f06HistoricalByteReconstruction"]
    assert (recovery["stagedObjects"], recovery["missingObjects"]) == (2725, 24)
    recovery["additionalSearches"].append(at["scan"])
    recovery.update(shareRootsWithIncompleteSearch=0, searchScope="File ordinari accessibili nei perimetri H e J esaminati.",
                    hExtendedUncReadErrors=0, inspectedNestedArchivesInFinalShareScan=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V74", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], previous, *at.values()])
    directory.mkdir()
    for name, payload in (("matrice.json", mbytes), ("conoscenza.json", encode(knowledge))):
        with (directory / name).open("xb") as file:
            file.write(payload)
        print(name, hashlib.sha256(payload).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
