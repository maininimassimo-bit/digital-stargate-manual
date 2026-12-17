"""Consolidate verified public evidence without closing open project criteria."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "4fe883b4bebee9755b70eedf50f32aac988c3905"
DOC = "docs/project/"
PREVIOUS = "docs/dsg-conoscenza-bkl046-bkl051-v68-20261206/conoscenza.json"
PREVIOUS_SHA = "fd81397b03756d7e40de0ea1dc0a69e58de39c57255bf144fc0d8137da728fb8"
SOURCES = {
    "anonymous": "bkl046-rilettura-dipendenze-v59-v68-20261206/riproduzione.json",
    "g280": "bkl046-ngc1850-g280-informazione-locale-20261206/riscontro.json",
    "iaDesign": "bkl046-ia-test-congiuntivo-20261206/riscontro.json",
    "responseRecovery": "bkl051-f06-recupero-risposte-336-20261206/riscontro.json",
    "archiveResponses": "bkl051-f06-ripristino-risposte-storiche-20261206/riscontro.json",
    "archiveObjects": "bkl051-f06-ricostruzione-storica-20261206/riscontro-ripristino.json",
    "archiveSupplement": "bkl051-f06-ricostruzione-storica-20261206/supplemento/riscontro-ripristino-pubblico.json",
}


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=25))
    raw = base64.b64decode(item["content"])
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if (item["path"], item["size"], item["sha"]) != (path, len(raw), blob):
        raise ValueError(f"GitHub readback differs: {path}")
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest()), json.loads(raw)


def main(directory):
    previous, knowledge = remote(PREVIOUS)
    assert previous["sha256"] == PREVIOUS_SHA
    matrix_pin, matrix = remote(knowledge["annexedClosureMatrix"]["path"])
    assert matrix_pin == knowledge["annexedClosureMatrix"]
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) == (7, 25, 19, 0, 0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    sources = {key: remote(DOC + path) for key, path in SOURCES.items()}
    reproduction_pin, replay = sources["anonymous"]
    assert (replay["rootDocuments"], replay["independentlyDiscoveredPins"], replay["dependenciesVerified"]) == (18, 167, 167)
    assert not replay["scientificClosureClaimed"]
    g280_pin, spectrum = sources["g280"]
    assert not spectrum["qualified"] and not spectrum["extractedLineFlux"]
    assert all(len(entry["cases"]) == 27 for entry in spectrum["results"].values())
    knowledge["BKL046"]["publicReadbackAnonymous"] = dict(
        evidence=reproduction_pin, rootDocuments=18, dependencyReferences=167,
        historicOriginalsExhaustivelyRead=False, standaloneScientificReplay=False)
    knowledge["BKL046"]["ngc1850G280LocalIdentifiability"] = dict(
        evidence=g280_pin, casesPerLine=27,
        retainedInformationRanges={
            line: data["peakToPeakFractionAll"] for line, data in spectrum["results"].items()},
        extractedLineFlux=False, independentSpectrumQualified=False)
    knowledge["BKL046"]["iaConfirmatoryJointDesign"] = dict(
        evidence=sources["iaDesign"][0], illustrativePowerDesign=True,
        eligibleIndependentEvaluationUnitsEstablished=0, confirmatoryApproval=False)
    recovery_pin, recovery = sources["responseRecovery"]
    assert recovery["syntheticClock"] and recovery["recoveryAssumedExactOriginalResponse"]
    assert not recovery["reacquisitionValidated"] and not recovery["productionQualified"]
    assert sum(model["pairs"] for s in recovery["sessions"] for model in s["models"].values()) == 3312
    historical_pin, historical = sources["archiveResponses"]
    assert (historical["membersVerified"], len(historical["recoveredResponses"])) == (1188, 15)
    assert not historical["boundToFrozen336PhysicalRoster"] and not historical["scientificAcceptance"]
    initial_pin, initial = sources["archiveObjects"]
    supplement_pin, supplement = sources["archiveSupplement"]
    assert initial["exactStagedObjects"] + supplement["additionalObjects"] == supplement["reconstructedObjects"] == 2722
    assert (supplement["expectedObjects"], supplement["remainingObjects"], supplement["reconstructedAliases"]) == (2749, 27, 10966)
    assert not initial["nativeReplay"] and not supplement["nativeReplay"]
    knowledge["BKL051"]["f06ExactResponseRecovery"] = dict(
        offlineConcept=recovery_pin, historicalMailbox=historical_pin,
        originalMessages=15, membershipChecked=1188,
        syntheticScenarioComparisons=3312, futurePhysicalRosterAcquired=False)
    knowledge["BKL051"]["f06HistoricalByteReconstruction"] = dict(
        evidence=[initial_pin, supplement_pin], stagedObjects=2722, expectedObjects=2749,
        missingObjects=27, historicAliasesMapped=10966, historicAliasesExpected=10995,
        nativeReplay=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V69",
                     inputHeadCommit=HEAD, evidence=[matrix_pin, previous, *(p for p, _ in sources.values())])
    directory.mkdir()
    raw = (json.dumps(knowledge, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    with (directory / "conoscenza.json").open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
