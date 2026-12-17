"""Reconcile the current public project knowledge and scoped closure evidence."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "24634a692e0b3a147fe84916af67e31ab8e11858"
DOC = "docs/project/"
MATRIX = DOC + "bkl046-matrice-chiusura-riscontri-v31-20261206/matrice.json"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v69-20261206/conoscenza.json"
PRIOR_SHA = "35961ba59d3dee7d05e9f5475701a8c1f884478201aea28a162e0836da514896"
SOURCES = {
    "cosmos": "bkl046-ngc1850-cosmos-archivio-617-20261206/riscontro-fenditura.json",
    "plate": "bkl046-ngc1850-cosmos-archivio-617-20261206/riscontro-astrometria.json",
    "hst": "bkl046-ngc1850-hst-spettri-617-20261206/riscontro.json",
    "wfi": "bkl046-ngc1850-wfi-rumore-fotonico-iniezioni-20261206/riscontro.json",
    "blu06": "bkl051-f06-ricostruzione-storica-20261206/ricerca-estesa/riscontro.json",
    "maps": "bkl051-serie02-09-replay-mappe-20261206/riscontro.json",
    "earlier": "bkl051-serie00-01-ricerca-mappe-20261206/riferimenti.json",
    "search": "bkl051-serie00-01-ricerca-mappe-20261206/ricerca-mappe.json",
}


def pin(path, raw):
    return dict(path=path, gitBlob=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
                length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=25))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: readback differs")
    return record, json.loads(raw)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main(directory):
    previous, knowledge = remote(PRIOR)
    assert previous["sha256"] == PRIOR_SHA
    matrix_pin, matrix = remote(knowledge["annexedClosureMatrix"]["path"])
    assert matrix_pin == knowledge["annexedClosureMatrix"]
    assert matrix_pin["sha256"] == "ac274fef56c53dbedd702ccdcd2022a4cf7192953838f5be3fd9a0e747516bf0"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7, 25, 19, 0, 0)
    assert all(a["open"] for a in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {key: remote(DOC + path) for key, path in SOURCES.items()}
    at = {key: pair[0] for key, pair in data.items()}
    val = {key: pair[1] for key, pair in data.items()}

    assert val["cosmos"]["targetFallsOutsideObservedSlit"] and not val["cosmos"]["extractedSourceSpectrum"]
    assert val["plate"]["targetExcludedFromFit"] and not val["plate"]["spectrumQualified"]
    assert all(row["heldOutMatches"] == 58 for row in val["plate"]["frames"])
    distances = [row["distanceDetectorPixels"] for row in val["cosmos"]["target"]]
    assert len(distances) == 2 and min(distances) > 590
    assert len(val["hst"]["tungstenInternalCalibrations"]) == 13
    assert val["hst"]["onFieldSlitlessDataset"] == "IBCH01VHQ"
    assert not val["hst"]["independentOpticalSpectrumQualified"]
    cases = val["wfi"]["cases"]
    assert len(cases) == 18 and all(c["earlierAmplitudesReplayed"] == 49 for c in cases)
    bounds = [r["targetProbabilityLowerBound"] for c in cases for r in c["levels"]
              if r["injectedADU"] == 16384]
    assert len(bounds) == 54 and min(bounds) > .997 and not val["wfi"]["physicalUpperLimitQualified"]

    matrix["evidenceByAxis"].extend([
        dict(axis="FILTER_COLOR/4", reviewedEvidence=[at[k] for k in ("cosmos", "plate", "hst")],
             measuredDomain="NGC 1850, sorgente 617, due pose COSMOS e censimento dei candidati HST.",
             supported="La fenditura COSMOS è lontana 593–595 pixel. Nel censimento HST l’unica posa ottica vicina non di calibrazione è il G280 già analizzato.",
             remaining="Trovare uno spettro indipendente utilizzabile e qualificare epoca, continuo, risposta e incertezza."),
        dict(axis="NOISE_FLUX/2", reviewedEvidence=[at["wfi"]],
             measuredDomain="Quattro pose WFI e 49 posizioni nella prova di iniezione condizionale.",
             supported="A 16.384 ADU il limite inferiore condizionale supera il 99,7% in tutti i 54 scenari, sotto le ipotesi congelate.",
             remaining="Calibrare il guadagno, verificare gli effetti del fondo, la copertura su dati indipendenti e il limite fisico di flusso."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V31", previousClosureMatrix=matrix_pin,
                  githubReadBackTip=HEAD, latestKnowledgeReconciliation=previous)
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX, mbytes)
    knowledge["BKL046"]["ngc1850IndependentArchiveCoverage"] = dict(
        evidence=[at[k] for k in ("plate", "cosmos", "hst")],
        cosmosTargetToSlitPixels=distances, hstInternalCalibrations=13,
        independentTargetSpectrumQualified=False)
    knowledge["BKL046"]["ngc1850WfiAddedPhotonNoise"] = dict(
        evidence=at["wfi"], conditionalCasesAt16384ADU=54, minimumBound=min(bounds),
        calibratedPhysicalFluxLimit=False)

    assert (val["blu06"]["verifiedObjects"], val["blu06"]["missingObjects"]) == (2724, 25)
    assert not val["blu06"]["nativeReplay"]
    assert (val["maps"]["replayedSeries"], val["maps"]["inputFrames"],
            val["maps"]["mapValuesCompared"], val["maps"]["mapValuesBitEqual"]) == (8, 60, 95109120, 95109120)
    assert not val["maps"]["scientificAcceptance"]
    assert val["earlier"]["totalFrames"] == 20 and val["earlier"]["mathematicalOracleValues"] == 23777280
    assert val["search"]["recoveredNativeMaps"] == 0
    knowledge["BKL051"]["f06HistoricalByteReconstruction"].update(
        evidence=knowledge["BKL051"]["f06HistoricalByteReconstruction"]["evidence"] + [at["blu06"]],
        stagedObjects=2724, missingObjects=25, historicAliasesMapped=10968)
    knowledge["BKL051"]["historicalNumericMapReproduction"] = dict(
        evidence=[at[k] for k in ("maps", "earlier", "search")], archivedSeriesCompared=8,
        exactArchivedMapValues=95109120, earlySeriesReferenceValues=23777280,
        earlyNativeMapsAvailable=False, nativeOperationReplay=False, physicalVarianceQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V70", inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"], previous, *at.values()])
    directory.mkdir()
    for name, raw in (("matrice.json", mbytes), ("conoscenza.json", encode(knowledge))):
        with (directory/name).open("xb") as f:
            f.write(raw)
        print(name, hashlib.sha256(raw).hexdigest(), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
