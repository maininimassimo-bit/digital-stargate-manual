"""Reconcile A826 first-pose and SMP31 independent-reference evidence."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
from statistics import median
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "27a990d7b303a8beb03a96255bd3440834ad4d11"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
PROJECT = "docs/project/"
MATRIX = PROJECT + "bkl046-matrice-chiusura-riscontri-v44-20261206/matrice.json"
A826 = PROJECT + "bkl046-30dor-a826-scipost-posa01-20261206/"
SMP31 = PROJECT + "bkl046-demcels-smp31-"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v82-20261206/conoscenza.json", "d1854c0a0c0f8dbe3d94e94c370caaa95f5a3a14d3ffd1f4170b4cc9026ae6dd"),
    "matrix": (PROJECT + "bkl046-matrice-chiusura-riscontri-v43-20261206/matrice.json", "7b6b98057a8aec80e8f2df926f66f899a653ae2d15858cd9873fab927fc1781d"),
    "readback": (PROJECT + "bkl046-rilettura-dipendenze-v82-20261206/riscontro.json", "8218d76de0c400116b681eeB53d187ea387056b1419b600f624b9f1d79f8f808".lower()),
    "a826Archive": (A826 + "riscontro-scipost.json", "76cc067902f2bc457b56ecf5bbced41ec4cdedccf830594b4d736fa7c2b8ddcd"),
    "a826Comparison": (A826 + "riscontro-posa01-ridotta.json", "44ca62cb786bb580c4f21ab7d4cd3d7b05cce98ef3c9a100ec9d8509e6ee1a39"),
    "a826Replica": (A826 + "replica-posa01-ridotta.json", "44ca62cb786bb580c4f21ab7d4cd3d7b05cce98ef3c9a100ec9d8509e6ee1a39"),
    "n6Replica": (SMP31 + "n6-controlli-luminosi-20261206/replica.json", "a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69"),
}
for name, folder, digest in (
    ("mosaic", "mosaicii-riferimento", "e58acfde236fc37d6250a454954c2e0940647f12466eb2a1e3c68b1f4bc15097"),
    ("wings", "mosaicii-ali", "88d49049c3f7fa0d3495e3db1affe05d13a69029274a9c93906ea9b6ca242965"),
    ("recovered", "file-esclusi", "8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21"),
    ("seventh", "settima-posa-psf", "e07c6dacdde9f86edfd6b0c886b30d9e9e9098860df030f6084489390edc9c1b"),
    ("ninth", "nona-posa-recupero", "074bc6505e09efe8951695c9286310600a527e27fa159ec83f7507b5cc534413"),
    ("raw", "segnale-raw-n6", "947ec67b5d589dea0649dbefb08cd7bb65901005cf932975bb8f0aa2d43aa38d"),
    ("n6", "n6-controlli-luminosi", "a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69"),
):
    INPUTS[name] = (SMP31 + f"{folder}-20261206/riscontro.json", digest)


def pin(path, raw):
    return dict(path=path, gitBlob=sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
                length=len(raw), sha256=sha256(raw).hexdigest())


def load(item):
    path, expected = item
    request = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent": "DigitalStarGate-knowledge-v83"})
    with build_opener(ProxyHandler({})).open(request, timeout=20) as response:
        payload = response.read(4_194_305)
    info = pin(path, payload)
    if len(payload) > 4_194_304 or info["sha256"] != expected:
        raise ValueError(f"{path}: exact snapshot differs")
    return info, json.loads(payload)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key, reviewedEvidence=evidence, measuredDomain=domain, supported=observed,
                remaining=remaining, reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto.")


def main(directory):
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = dict(zip(INPUTS, pool.map(load, INPUTS.values()), strict=True))
    pins = {k: v[0] for k, v in sources.items()}
    content = {k: v[1] for k, v in sources.items()}
    knowledge, matrix, readback = (content[k] for k in ("previous", "matrix", "readback"))
    assert knowledge["annexedClosureMatrix"] == pins["matrix"]
    assert matrix["schema"].endswith("_V43") and knowledge["schema"].endswith("_V82")
    assert [len(matrix[k]) for k in ("families", "openAxes", "openOwnerCriteria")] == [7, 25, 19]
    assert all(c["open"] for c in matrix["openAxes"])
    assert matrix["criteriaPromoted"] == matrix["scientificClosures"] == 0
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    assert readback["dependencies"] == readback["exactVerified"] == 261

    archive, comparison = (content[k] for k in ("a826Archive", "a826Comparison"))
    assert archive["archiveContentVerified"] and archive["verifiedInputIfus"] == 24
    assert archive["counterDelta"]["oom_kill"] == 0
    assert len(archive["products"]) == 5 and archive["products"]["DATACUBE_FINAL.fits"]["shapeZYX"] == [3801, 309, 319]
    assert comparison == content["a826Replica"]
    assert comparison["archiveReceiptSha256"] == pins["a826Archive"]["sha256"]
    assert comparison["candidateSha256"] == archive["products"]["DATACUBE_FINAL.fits"]["sha256"]
    assert comparison["channelOffsetsAngstrom"] == [0]*5
    assert not archive["scientificEquivalenceVerified"] and not comparison["scientificEquivalenceVerified"]
    supports = {region: row["commonValid"] for region, row in comparison["comparisons"].items()}
    assert supports == {"target25": 14, "annulus1.5-6arcsec": 376, "annulus6-10arcsec": 1668}
    assert all(row["maskDisagreement"] == 0 for row in comparison["comparisons"].values())
    contrasts = {
        region: [row[f"contrastSides{s}"]["difference"]["median"] for s in (1, 2)]
        for region, row in comparison["comparisons"].items()
    }

    tags = ("mosaic", "wings", "recovered", "seventh", "ninth", "raw", "n6", "n6Replica")
    mosaic, wings, recovered, seventh, ninth, raw, n6, n6_replica = (content[k] for k in tags)
    assert all(content[tag]["scientificClosure"] is False for tag in tags)
    assert mosaic["independentInstrumentAndEpoch"] and not mosaic["sameBandpassAsDeMCELS"]
    assert not wings["integratedCoreCompared"] and not wings["photometricBandpassDifferenceModeled"]
    assert wings["evidence"]["mosaicReport"] == pins["mosaic"]["sha256"]
    assert recovered["sameVersionPairsOnly"] and not recovered["exactMosaicMembershipVerified"]
    assert seventh["inputs"]["recoveredReport"] == pins["recovered"]["sha256"]
    assert ninth["pins"]["recoveredReport"] == raw["pins"]["recovered"] == pins["recovered"]["sha256"]
    assert seventh["independentShortObservationsAdded"] == 1 and not ninth["sameExposureTruthAvailable"]
    assert n6 == n6_replica and n6["pins"]["raw"] == pins["raw"]["sha256"]
    assert n6["pixelsExamined"] == 4194304 and n6["sameAmplifier"] == "A" and n6["rawThresholdADU"] == 46251
    offsets = [row["relativeToFaintTraining"] for row in n6["candidates"]]
    assert len(offsets) == 24 and len(n6["excluded"]) == 52 and max(offsets) < 0
    within = sum(abs(v) <= .05 for v in offsets)
    assert within == 14 and not n6["absoluteLinearityQualified"]

    a826_tags = ("a826Archive", "a826Comparison", "a826Replica")
    axes = {row["id"] for row in matrix["openAxes"]}
    assert {"DIFFUSE_BACKGROUND/3", "SATURATION_BLEND/1", "SATURATION_BLEND/4"} <= axes
    matrix["evidenceByAxis"].extend([
        axis("DIFFUSE_BACKGROUND/3", [pins[k] for k in a826_tags],
             "Posa MUSE A826 1 con 24 IFU, cinque canali OH e riferimento ESO della stessa posa.",
             "Confronto riprodotto byte per byte. Stesso supporto nei canali e nelle regioni. Al bersaglio 14 spaxel su 25, differenza mediana di contrasto −0,397 sui canali adiacenti.",
             "Ripetere sulle pose 2–4 e sul cubo combinato. Quantificare covarianza spaziale e spettrale."),
        axis("SATURATION_BLEND/1", [pins[k] for k in ("recovered", "raw", "n6", "n6Replica")],
             "Due pose DeMCELS e censimento dei massimi vicini alla saturazione sullo stesso amplificatore A di N6.",
             "Su 76 massimi selezionati, 24 controlli utilizzabili producono uno scarto mediano −4,16%, con 14 entro il 5%.",
             "Separare gli effetti di risposta, PSF e calibrazione con controlli indipendenti. La linearità assoluta resta aperta."),
        axis("SATURATION_BLEND/4", [pins[k] for k in ("mosaic", "wings", "seventh", "ninth")],
             "SMP31 con due pose DeMCELS recuperate e osservazioni Mosaic II di un altro strumento ed epoca.",
             "È disponibile una settima posa breve. La nona posa satura ha confronti condizionali di recupero. Mosaic II fornisce supporto nelle corone e nessun confronto integrato del nucleo.",
             "Validare il nucleo con riferimento indipendente a risoluzione e risposta dichiarate, tenendo conto della banda passante e dei limiti dei pixel."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V44",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    matrix_bytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, matrix_bytes)
    k46 = knowledge["BKL046"]
    k46["publicReadbackAnonymousV82"] = dict(evidence=pins["readback"], verifiedPins=261)
    k46["museA826FirstScipostExposure"] = dict(
        evidence=[pins[k] for k in a826_tags], archiveVerified=True, ifus=24, products=5,
        tarBytes=archive["tarBytes"], support=supports, contrastDifferenceMedians=contrasts,
        channelOffsetsAngstrom=comparison["channelOffsetsAngstrom"], varianceScope=comparison["varianceScope"],
        combinedCubeVerified=False, scientificClosure=False, nativePixInsightQualification=False)
    k46["smp31IndependentWingsAndN6BrightnessTest"] = dict(
        evidence=[pins[k] for k in tags], stellarControls=len(offsets), stellarControlsWithinFivePercent=within,
        fractionalRange=[min(offsets), max(offsets)], fractionalMedian=median(offsets),
        comparedIntegratedCoreWithMosaicII=False, sameBandpass=False, absoluteLinearityQualified=False,
        scientificClosure=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V83", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], *pins.values()])
    directory.mkdir()
    for name, payload in (("matrice.json", matrix_bytes), ("conoscenza.json", encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name, sha256(payload).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
