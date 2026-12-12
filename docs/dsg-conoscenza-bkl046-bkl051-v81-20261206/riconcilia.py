"""Reconcile SMP31 and SMP34 spatial evidence and known limits."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "05444785dc9ac4216b88d59c635d12b07e60b83b"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
P = "docs/project/"


MATRIX = P + "bkl046-matrice-chiusura-riscontri-v42-20261206/matrice.json"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v80-20261206/conoscenza.json", "7f046f77b8a4e6c8854ffc284decdc3f5c8a2e93610b77805e93a928d87f60bf"),
    "matrix": (P + "bkl046-matrice-chiusura-riscontri-v41-20261206/matrice.json", "6eec43102772dae225716112804f2ccd5988cdcb7f6f426957976e67c050da35"),
    "readback": (P + "bkl046-rilettura-dipendenze-v80-20261206/riscontro.json", "492099c72ce365f0e4c5b9699a12bf65c9d1721a21b3d9bbd38b5293a78c99a5"),
}
for label, folder, digest in (
    ("held", "smp31-psf-controlli-trattenuti", "ba5613ff9bc652940b4ce4b9407691069fb419355af8fe6ebb1d974e700f692b"),
    ("realSpatial", "smp31-recupero-residui-spaziali", "0a20be95d647776ed590c8b53dcf6d67360721ef592c31a55a1502467b8bf3c3"),
    ("hidden", "smp31-controllo-590s-residui-spaziali", "57a483c8af643b0972e06e29c4d38a2cf965b6b3888313617417ebb7ed8ed435"),
    ("controlFactorial", "smp31-controllo-590s-scala-registrazione", "af71d046d36ef1665a6a29ce0a53771229d8d1dd42f0394069b736d65fff8af9"),
    ("realFactorial", "smp31-saturazione-reale-scala-registrazione", "ac4f7e57d132febe06d09f9d6893d603cb3eac27c73b6655b7a1fd206bcb26ce"),
    ("smp34", "smp34-residui-spaziali", "f7aff441efc7084b868b36d228921732fa779fad7d1557a6c86f5bf7540eb102"),
):
    INPUTS[label] = (P + f"bkl046-demcels-{folder}-20261206/riscontro.json", digest)


def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v81"})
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
    knowledge, matrix, readback = (content[k] for k in ("previous", "matrix", "readback"))
    assert knowledge["annexedClosureMatrix"] == pins["matrix"]
    assert matrix["schema"].endswith("_V41") and knowledge["schema"].endswith("_V80")
    assert [len(matrix[k]) for k in ("families", "openAxes", "openOwnerCriteria")] == [7, 25, 19]
    assert all(r["open"] for r in matrix["openAxes"])
    assert matrix["criteriaPromoted"] == matrix["scientificClosures"] == 0
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0 and not knowledge["BKL051"]["canonicalAdmission"]
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 244

    held, spatial, hidden, controlled, real, smp34 = (
        content[k] for k in ("held", "realSpatial", "hidden", "controlFactorial", "realFactorial", "smp34")
    )
    assert all(r["scientificClosure"] is False for r in (held, spatial, hidden, controlled, real, smp34))
    assert hidden["relatedRealRecoverySpatialSha256"] == pins["realSpatial"]["sha256"]
    assert controlled["previousReportSha256"] == pins["hidden"]["sha256"]
    assert real["priorSpatialResultSha256"] == pins["realSpatial"]["sha256"]
    assert real["artificialMaskControlSha256"] == smp34["inputs"]["smp31Control"] == pins["controlFactorial"]["sha256"]
    repeat_evidence = knowledge["BKL046"]["smp31RealMaskRecoveryWithIndependentProxy"]["evidence"]
    assert any(p["sha256"] == held["priorBrightComparisonSha256"] for p in repeat_evidence)
    assert len({p["short"] for p in held["pairs"]}) == 6 and len(held["pairs"]) == 12
    bright = [v for pair in held["pairs"] for v in pair["bright"].values()]
    assert len(bright) == 24 and all(v["heldBelow"] and v["heldAbove"] for v in bright)
    assert [spatial["totalChecksAgainstPinnedPhotometry"], hidden["integratedComparisonsReproduced"],
            controlled["priorSpatialReductionsReproduced"], real["reproducedNarrowAlignedApertures"],
            smp34["reproducedPriorIntegratedMeasurements"]] == [51, 576, 1152, 51, 768]

    s = spatial["summary"]["2.5"]
    assert (s["withinFivePercentIntegrated"], s["withinIntegratedWithMoreThanFivePercentAbsoluteResidual"],
            s["withinIntegratedWithMoreThanFivePercentInAtLeastOneQuadrant"]) == (14, 14, 8)
    assert hidden["controlFrameCount"] == controlled["independentLongControlFrames"] == 1
    assert hidden["summary"]["commonPSF"]["base"]["2.5"]["withinWithAbsoluteResidualOverFivePercent"] == 27
    c = controlled["summary"]["commonPSF"]["2.5"]["contrasts"]
    scale = c["signedFluxDifference"]["scaleWideMinusNarrowWithoutAlignment"]["median"]
    alignment = c["summedAbsolutePixelDifference"]["alignmentAtNarrowScale"]
    assert round(100*scale,2) == 3.50 and alignment["negative"] == 43
    real_narrow = real["summary"]["2.5"]["narrowAligned"]
    assert real_narrow["cases"] == 17 and real["sameLongProxyAllVariants"] and not real["sameExposureTruthAvailable"]
    assert [real_narrow[k] for k in ("integratedPass","spatialPass","bothApertureAndEveryQuadrantPass")] == [14,0,6]
    assert all(v["spatialPass"] == 0 for row in real["summary"].values() for v in row.values())

    second = smp34["summary"]["commonPSF"]["2.5"]
    assert (smp34["measuredLongFrames"], smp34["matchedExposurePairs"], len(smp34["omittedPairs"])) == (5,8,7)
    assert second["shiftedNarrow"]["absoluteResidualLowerThanNarrowUnshifted"] == 48
    assert [second[k]["bothIntegratedAndAbsoluteWithinFivePercent"] for k in ("base","shiftedNarrow")] == [19,23]
    assert [second[k]["integratedAndAllQuadrantsWithinFivePercent"] for k in ("base","shiftedNarrow")] == [5,4]
    assert smp34["artificialHidingOfOriginallyMeasuredPixels"] and not smp34["trueSaturationRecoveryVerified"]

    evidence = [pins[k] for k in ("realSpatial", "hidden", "controlFactorial", "realFactorial", "smp34")]
    axis_ids = {row["id"] for row in matrix["openAxes"]}
    assert {"SATURATION_BLEND/1","SATURATION_BLEND/4"} <= axis_ids
    matrix["evidenceByAxis"].extend([
        axis("SATURATION_BLEND/1", [pins["held"], pins["realFactorial"]],
             "SMP31, pose brevi e riferimento lungo condiviso, stelle comparate a PSF comune e prova di sensibilità fotometrica su pose sature.",
             "I 24 confronti delle stelle luminose sono entro gli estremi delle stelle deboli fuori fit; sulle pose sature 14/17 casi entro soglia integrata con scala stretta e correzione, 0/17 entro soglia assoluta per pixel.",
             "Verificare linearità nel regime del bersaglio, repliche lunghe indipendenti e incertezza della fotometria del recupero."),
        axis("SATURATION_BLEND/4", evidence,
             "SMP31 e SMP34 in N662, ricostruzioni vere solo per SMP31 e maschere proiettate su pixel osservati in entrambi i controlli.",
             "A 2,5 arcsec il controllo SMP34 migliora in scarto assoluto in 48/64 combinazioni con correzione a scala stretta, mentre i casi entro soglia simultaneamente in tutti i quadranti e sul totale scendono da 5 a 4.",
             "Misurare le strutture false e l'incertezza spaziale con una verità osservata indipendente, espandere il dominio di morfologie e qualificare la pipeline nativa."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V42",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    k46 = knowledge["BKL046"]
    k46["publicReadbackAnonymousV80"] = dict(evidence=pins["readback"], verifiedPins=244)
    k46["smp31Smp34SpatialRecoveryTransfer"] = dict(
        evidence=[pins["held"], *evidence], brightComparisonsWithinHeldRange=24,
        smp31RealIntegratedPassButSpatialPixelFail=14,
        smp31RealNarrowAlignedAt2p5Arcsec=real_narrow,
        smp31ControlledScaleEffectMedianPercentagePoints=100*scale,
        smp31ControlledAlignmentResidualImproved=alignment["negative"],
        smp34At2p5Arcsec={k: second[k] for k in ("base","shiftedNarrow","wideUnshifted","shiftedWide")},
        independentLongSmp31Replicates=0, measuredSmp34LongFrames=5, smp34MasksTransferred=True,
        terminalScientificAcceptance=False, nativePixInsightQualification=False,
    )
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V81", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], *pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json", mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

