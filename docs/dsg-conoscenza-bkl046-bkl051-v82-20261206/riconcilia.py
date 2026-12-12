"""Reconcile SMP31 reference dependence and empirical restoration kernels."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "b5fcfca882a5b7cd8d9182d73ec253f221503036"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
P = "docs/project/"



MATRIX = P + "bkl046-matrice-chiusura-riscontri-v43-20261206/matrice.json"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v81-20261206/conoscenza.json", "63f15e73309ebb99602934a488a238fd7219ef5c1db1f1e8fba3770fad140ac7"),
    "matrix": (P + "bkl046-matrice-chiusura-riscontri-v42-20261206/matrice.json", "cadcecae6dfc8843e4523f6ee95902b905ab6157818f4dd022be0c99ab0b73d3"),
    "readback": (P + "bkl046-rilettura-dipendenze-v81-20261206/riscontro.json", "6884a84273fab2099ec1115e1bc167fb064cc9d340e2771a97be081c5c6374b4"),
}
for label, folder, digest in (
    ("dispersion", "dispersione-template", "65bec7e46900d68f2c162e9572f9383c4ee706f37e6c46678c64b6cf3c339af9"),
    ("coherence", "coerenza-residui", "15a334134c3333be9d28745b1fbfcc5f2b219b094c0339d10e43e52977dfa285"),
    ("alternate", "riferimento-breve-escluso", "6bb807b6e64fdb84876fbc0eb272fc1efe41499f23c4ef787685c365269e4cce"),
    ("nights", "riferimento-notti-distinte", "057320c3fdb55903f6e0423b60be37825110a064da7471e59446772ad78056f4"),
    ("empirical", "psf-empirica", "2f956bb4143170d1b51c4cb184167852003c782cbbeefdf509f5aef68c2f184f"),
    ("final", "psf-empirica-ricostruzioni", "5f4fdc21d104d3fef463d38d0ac99aed1477b8c5ec62ca6f8954fec6ad8ee86d"),
    ("kernel", "kernel-empirico-riempimento", "88cce486779a80e023889da2f95baf540b3d2e50056eccb7c85218edd58aded2"),
    ("fill", "riempimento-empirico-reale", "4b4513ef8baab109c7d96c182b3ef93caa09e43cfc15c8e0094dec019f859565"),
    ("factorial", "riempimento-e-psf-finale", "ef3874e3a098e4d70793bfb5ddddce910f7ad4f98eb1e11f63f0c48619afd1d6"),
):
    INPUTS[label] = (P + f"bkl046-demcels-smp31-{folder}-20261206/riscontro.json", digest)


def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v82"})
    with build_opener(ProxyHandler({})).open(req, timeout=20) as res:
        data = res.read(4194305)
    info = pin(path, data)
    if len(data) > 4194304 or info["sha256"] != expected:
        raise ValueError(f"{path}: exact snapshot differs")
    return info, json.loads(data)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key, reviewedEvidence=evidence, measuredDomain=domain, supported=observed,
                remaining=remaining, reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto.")





def main(directory):
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources = dict(zip(INPUTS, pool.map(load, INPUTS.values()), strict=True))
    pins = {k: v[0] for k, v in sources.items()}
    content = {k: v[1] for k, v in sources.items()}
    knowledge, matrix, readback = (content[k] for k in ("previous","matrix","readback"))
    assert knowledge["annexedClosureMatrix"] == pins["matrix"]
    assert matrix["schema"].endswith("_V42") and knowledge["schema"].endswith("_V81")
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")] == [7,25,19]
    assert all(c["open"] for c in matrix["openAxes"])
    assert matrix["criteriaPromoted"] == matrix["scientificClosures"] == 0
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0 and not knowledge["BKL051"]["canonicalAdmission"]
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 251
    tags = ("dispersion","coherence","alternate","nights","empirical","final","kernel","fill","factorial")
    dispersion,coherence,alternate,nights,empirical,final,kernel,fill,factorial = (content[k] for k in tags)
    assert all(content[tag]["scientificClosure"] is False for tag in tags)
    for result,field,expected in (
        (coherence,"dispersionReportSha256","dispersion"),
        (nights["pins"],"heldResult","alternate"),
        (empirical,"nocturnalControlSha256","nights"),
        (final["evidence"],"empiricalReport","empirical"),
        (kernel["evidence"],"finalReport","final"),
        (fill["evidence"],"kernelReport","kernel"),
        (factorial["evidence"],"fillReport","fill"),
        (factorial["evidence"],"finalReport","final"),
    ):
        assert result[field] == pins[expected]["sha256"]
    assert alternate["evidence"]["coherenceReport"] == pins["coherence"]["sha256"]
    assert [dispersion["matchedApertureSums"],coherence["restoredApertureSumsVerified"],
            alternate["originalApertureSumsReproduced"],fill["originalIntegratedAndSpatialMeasurementsReproduced"],
            factorial["restoredApertureSumsReproduced"]] == [51]*5
    quarter = "2.5"
    share = dispersion["summary"][quarter]
    assert share["longFrames"]==7 and share["dependentPairs"]==11
    assert coherence["rawResidual"][quarter]["positiveCosines"]==28
    assert coherence["afterRemovingRadialMeans"][quarter]["positiveCosines"]==28
    assert alternate["longFramesCompared"]==8 and alternate["shortReferencesDisjointFromSameLongRestoration"]
    assert alternate["reference590DefinesGridButPixelsExcludedFromShortReference"]
    ratios=[p["apertures"][quarter]["rmsHeldOutShortOver590"] for p in alternate["paired"]]
    cells={name:alternate["metrics"][name]["raw"][quarter]["medianCosine"] for name in ("versus590","versusHeldOutShort")}
    assert len(ratios)==8 and max(ratios)<.57 and cells["versusHeldOutShort"]<cells["versus590"]
    ni=nights["metricsByScaleAperture"][quarter][quarter]
    long=[v["rmsRelativeTo590Signal"] for v in ni["shortOver590"].values()]
    short=[v["rmsRelativeTo590Signal"] for v in ni["shortNightPairs"]]
    assert len(short)==len(long)==3 and min(long)>max(short)
    assert empirical["summary"]["nebula"]["shapeOnlyRmsOverReference"]["empiricalImproves"]==6
    rs=final["summary"]["restoredNebulae"]["shapeOnlyRmsOverReference"]
    assert (rs["empiricalLowerAbsoluteError"],rs["comparisons"])==(16,17)
    assert kernel["byMetric"]["shapeOnlyRms"]["lowerEmpirical"]==151 and kernel["byMetric"]["shapeOnlyRms"]["count"]==178
    assert kernel["byLong"]["c4d_190109_072858"]["scaledRms"]["medianPairedChange"]>0
    fill_rows=fill["summary"][quarter]
    assert [(fill_rows[k]["withinFivePercentIntegrated"],fill_rows[k]["withinFivePercentAbsoluteSpatial"])
            for k in ("legacyGaussian","remappedGaussian","remappedEmpirical")]==[(14,0),(15,0),(17,4)]
    outcomes=factorial["summary"]
    assert factorial["fixedSupportForSixBranches"] and not factorial["sameExposureGroundTruthAvailable"]
    assert [outcomes[k][p]["jointApertureAndPixelWithinFivePercent"]
            for k in ("legacy","remappedGaussian","remappedEmpirical") for p in ("gaussian","empirical")]==[10,15,10,15,12,17]

    axes={r["id"] for r in matrix["openAxes"]}
    assert {"SATURATION_BLEND/1","SATURATION_BLEND/4"} <= axes
    matrix["evidenceByAxis"].extend([
        axis("SATURATION_BLEND/1",[pins[k] for k in ("alternate","nights","empirical")],
             "SMP31, pixel non saturi in sei pose brevi, riferimento lungo unico e confronti a PSF allargata con soli calibratori stellari.",
             "Con riferimento alternativo composto da pose brevi escluse, l'RMS è il 21,5–56,8% dell'RMS contro la posa da 590,7 s. Lo scarto rispetto alla posa lunga compare nei tre gruppi di date disgiunti.",
             "Distinguere risposta e calibrazione con più riferimenti lunghi e misurare la linearità prossima alla saturazione."),
        axis("SATURATION_BLEND/4",[pins[k] for k in tags],
             "SMP31, 17 ricostruzioni delle otto pose sature. Verifica di ripetibilità a supporto comune, test fuori fit delle stelle e confronto fra kernel positivi di riempimento e PSF finale.",
             "Al confronto gaussiano fissato, 17/17 casi entro soglia integrata e 4/17 entro soglia spaziale con riempimento empirico. Con convoluzione reciproca finale a PSF empirica, 17/17 entro entrambe le soglie, contro 15/17 con riempimento gaussiano riportato.",
             "Verificare la struttura a risoluzione dichiarata contro dati indipendenti e quantificare l'incertezza. Il risultato alla PSF finale non dimostra l'accuratezza a risoluzione nativa."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V43",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,mbytes)
    k46=knowledge["BKL046"]
    k46["publicReadbackAnonymousV81"]=dict(evidence=pins["readback"],verifiedPins=251)
    k46["smp31ReferenceAndEmpiricalKernelReconstruction"]=dict(
        evidence=[pins[k] for k in tags],commonSquaredResidualShareWithSharedReference=share["commonSquaredResidualShareRange"],
        alternativeReferenceRmsRatio=[min(ratios),max(ratios)],medianResidualCosineByReference=cells,
        shortToLongNightRmsRange=[min(long),max(long)],betweenShortNightsRmsRange=[min(short),max(short)],
        heldStarKernelImprovement=kernel["byMetric"]["shapeOnlyRms"],
        gaussianFinalSpatialSupportAt2p5Arcsec=fill_rows,reciprocalFinalOutcomesAt2p5Arcsec=outcomes,
        photometricLinearityQualified=False,scientificClosure=False,nativePixInsightQualification=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V82",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],*pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))

