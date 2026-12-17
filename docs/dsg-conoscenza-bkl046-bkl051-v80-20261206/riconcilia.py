"""Reconcile measured recovery and near-limit DECam controls for SMP31."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

HEAD = "7d32333aa17594904638c1d16008e45d75fc2595"
RAW = "https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
P = "docs/project/"

SUFFIX = "-20261206"
MATRIX = P + "bkl046-matrice-chiusura-riscontri-v41" + SUFFIX + "/matrice.json"
INPUTS = {
    "previous": ("docs/dsg-conoscenza-bkl046-bkl051-v79-20261206/conoscenza.json", "7a55f36e34f2a054a75ec460d146b6a302df94edb84df3e850d8603c612074be"),
    "matrix": (P + "bkl046-matrice-chiusura-riscontri-v40-20261206/matrice.json", "7ebc262bd968c0008082f85500d72e7623b949b9f2d571c39c6d1fdcb9edccdd"),
    "readback": (P + "bkl046-rilettura-dipendenze-v79-20261206/riscontro.json", "f21ecd0c56d66b83f51310741e1613a6e5192659a7eed23cac445608698b3191"),
}
for label, folder, digest in (
    ("recovery", "recupero-reale-controllo-590s", "d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"),
    ("stress", "recupero-reale-sensibilita-scala", "9c6c08b8281e4fc3a6b60bfe4cf790cc3c529207f8a1e2bce89a579ea9c9de58"),
    ("omission", "recupero-reale-scala-omissioni", "c6ec59aaf6275beb285809b3fdb93789de170f2dafd23af48e0606131ffd1615"),
    ("coverage", "linearita-copertura-stelle", "8986b6e95cbe6f63d03d5cbc3c84ffdf94dfa9bd53724eb82e9efc2a6a786711"),
    ("bright", "controlli-luminosi-s1", "16061e18bba702828931e70890e96b30c335eb65df066655ad177ca3b66f4089"),
    ("gaia", "controlli-luminosi-gaia", "9d06f74e6bed617bd356f1e41eed0be01d326349978973fc0fe71a1875166ef4"),
    ("repeat", "controlli-luminosi-ripetizione-psf", "fb76edea20bd517dd816adb04e8f779db013e405bdd96f2ea8b6df8b9e36226e"),
):
    INPUTS[label] = (P + f"bkl046-demcels-smp31-{folder}{SUFFIX}/riscontro.json", digest)


def pin(path, raw):
    return {"path": path, "gitBlob": sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
            "length": len(raw), "sha256": sha256(raw).hexdigest()}


def load(item):
    path, expected = item
    req = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent":"DigitalStarGate-knowledge-v80"})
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



def extrema(values):
    values = tuple(values)
    return [min(values), max(values)]


def main(directory):
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources = dict(zip(INPUTS, pool.map(load, INPUTS.values()), strict=True))
    pins = {k: v[0] for k, v in sources.items()}
    content = {k: v[1] for k, v in sources.items()}
    knowledge, matrix, readback = (content[k] for k in ("previous", "matrix", "readback"))
    assert knowledge["annexedClosureMatrix"] == pins["matrix"]
    assert matrix["schema"].endswith("_V40") and knowledge["schema"].endswith("_V79")
    assert [len(matrix[k]) for k in ("families", "openAxes", "openOwnerCriteria")] == [7, 25, 19]
    assert all(row["open"] for row in matrix["openAxes"])
    assert matrix["criteriaPromoted"] == matrix["scientificClosures"] == 0
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert knowledge["BKL051"]["canonicalAdmission"] is False
    assert readback["dependencies"] == readback["exactVerified"] == readback["publicSnapshotMatches"] == 236

    recovery, stress, omission, coverage, bright, gaia, repeat = (
        content[k] for k in ("recovery", "stress", "omission", "coverage", "bright", "gaia", "repeat")
    )
    assert all(report["scientificClosure"] is False for report in
               (recovery, stress, omission, coverage, bright, gaia, repeat))
    assert recovery["proxyNativeCoreDQZero"] and not recovery["sameExposureGroundTruthAvailable"]
    assert not recovery["trainedOnNebularFlux"] and all(c["masksFillOnlyDQ3or4"] for c in recovery["cases"])
    assert len(recovery["cases"]) == 17 and len({c["long"] for c in recovery["cases"]}) == 8
    for report, key in ((stress, "recoveredProductSha256"), (omission, "sourceRecoverySha256")):
        assert report[key] == pins["recovery"]["sha256"]
    assert omission["allEightProxyFitsReproducedOnActualFITS"]
    radii = {}
    for radius in (1.5, 2.5, 3.5):
        rows = [r for c in recovery["cases"] for r in c["radii"] if r["radiusArcsec"] == radius]
        assert len(rows) == 17
        filled = [r["filled"]["fractionalDifference"] for r in rows]
        omitted = omission["byRadius"][str(radius)]
        stressed = stress["byRadius"][str(radius)]
        nominal = sum(abs(v) <= .05 for v in filled)
        assert nominal == omitted["nominalWithinFivePercent"] == stressed["nominalWithinFivePercent"]
        radii[str(radius)] = dict(
            filledDifferenceRange=extrema(filled),
            measuredPixelsOnlyDifferenceRange=extrema(
                r["measuredPixelsOnly"]["fractionalDifference"] for r in rows),
            nominalWithinFivePercent=nominal,
            matchedOmission=omitted,
            heldStarSensitivity=stressed,
        )
    assert [row["nominalWithinFivePercent"] for row in radii.values()] == [0, 14, 15]
    assert stress["intervalsAreNotConfidenceIntervals"]
    assert gaia["sourceCandidatesSha256"] == repeat["sourceImageCandidatesSha256"] == pins["bright"]["sha256"]
    assert repeat["sourceBrightCatalogSha256"] == pins["gaia"]["sha256"]
    assert sum(c.get("detectedInBothPoses", False) for c in bright["candidates"]) == len(gaia["sources"]) == 4
    stars = {s["dr4"]["sourceId"]: s for s in gaia["sources"] if s["dr4"]["photVariableFlag"] == "NON_VARIABLE"}
    assert set(stars) == {c["sourceId"] for c in repeat["cases"]}
    frames = {c["short"] for c in repeat["cases"]}
    assert repeat["shortCount"] == len(frames) == 6 and len(repeat["cases"]) == 12
    assert len({c["long"] for c in repeat["cases"]}) == 1
    assert repeat["comparisonScaleReestimatedFromFainterNativeApertures"] and repeat["commonPSFOnBrightControlApertures"]
    controls = {}
    for sid, star in sorted(stars.items()):
        selected = [c for c in repeat["cases"] if c["sourceId"] == sid]
        assert len(selected) == 6 and {c["short"] for c in selected} == frames
        controls[sid] = dict(
            fractionOfRawThreshold=star["peakFractionOfRawThreshold"],
            gaiaNeighborCount=len(star["dr4"]["neighborsWithinAperture"]),
            differenceRangeByRadius={
                str(radius): extrema(r["commonPsfDifference"] for c in selected for r in c["results"]
                                    if r["radiusArcsec"] == radius)
                for radius in (2.5, 3.5)
            },
        )

    cohort_ranges = {}
    for cohort in sorted({s["cohort"] for s in coverage["stars"]}):
        candidates = [s for s in coverage["stars"] if s["cohort"] == cohort]
        rows = [s for s in candidates if s.get("sameAmplifier") and "rawPeakFractionOfThreshold" in s["long"]]
        assert len(candidates) == 15 and len(rows) == {"held": 8, "training": 9}[cohort]
        cohort_ranges[cohort] = dict(candidates=len(candidates), eligibleStars=len(rows), range=extrema(
            s["long"]["rawPeakFractionOfThreshold"] for s in rows))
    evidence = [pins[k] for k in ("recovery", "stress", "omission", "coverage", "bright", "gaia", "repeat")]
    assert "SATURATION_BLEND/1" in {r["id"] for r in matrix["openAxes"]}
    matrix["evidenceByAxis"].append(axis(
        "SATURATION_BLEND/1", evidence,
        "DECam DeMCELS, SMP31. Maschere DQ reali, 8 pose lunghe, 17 coppie, riferimento non mascherato da 590,7106 s. Controlli stellari nello stesso amplificatore.",
        "Entro ±5% per 0/17, 14/17 e 15/17 casi alle aperture 1,5, 2,5 e 3,5 arcsec. A 2,5 arcsec 13/16 restano entro soglia per tutte le omissioni ammesse, mentre 0/17 vi restano in tutti gli stress a stella singola. Le differenze dei controlli luminosi dipendono da posa e apertura anche a PSF comune.",
        "Misurare la risposta prossima alla saturazione con controlli nel regime di segnale del bersaglio, riferimenti fotometrici ed esposizioni lunghe indipendenti, e verificare l'incertezza del recupero con dati nativi rappresentativi."
    ))
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V41",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    knowledge["BKL046"]["publicReadbackAnonymousV79"] = {"evidence": pins["readback"], "verifiedPins": 236}
    knowledge["BKL046"]["smp31RealMaskRecoveryWithIndependentProxy"] = dict(
        evidence=evidence, longFrames=8, compatiblePairs=17, singleLongProxyExposureSeconds=recovery["proxyExposureSeconds"],
        apertures=radii, faintCalibratorRawPeakFractionByCohort=cohort_ranges, brightControls=controls,
        sameExposureTruthAvailable=False, independentLongReplicates=0,
        absoluteLinearityQualified=False, nativePixInsightQualification=False, scientificClosure=False,
    )
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V80", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], *pins.values()])
    directory.mkdir()
    for name, payload in (("matrice.json", mbytes), ("conoscenza.json", encode(knowledge))):
        with (directory / name).open("xb") as file:
            file.write(payload)
        print(name, sha256(payload).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

