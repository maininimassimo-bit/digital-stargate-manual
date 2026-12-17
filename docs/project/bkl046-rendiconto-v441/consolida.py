"""Reconcile five verified N11B reports with the original residual criteria."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = "1d95708f754755fd09730e7acb128cf1aa354503"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v440-Visite-N11B-20261209.zip",
                  "e1422e7955674f6a657e45b7c3f4875cb893211dbb5ca9e23a11189f6b3b284d")
STUDIES = {
    "mosaic": ("fbf3e8cc97035387b176ca7e6f0718945502b5ee", "bkl046-n11b-mosaico-provenienza-20261209",
               "BKL046-N11B-Mosaico-Provenienza-20261209.zip",
               "dd4b25cefb736fc7cf06cbc574878983d8ec6222e6d7a6e7a83f79c9ae5f88da"),
    "wifesCoverage": ("b6dc465fc0cd83c5c9eb2956e6d89f55dc897ed1", "bkl046-n11b-copertura-wifes-20261209",
                      "BKL046-N11B-Copertura-WiFeS-20261209.zip",
                      "ef9280474cd86c154f45d8b2f6dcc9446c95067f2908e32d75dcb6c2ae1d7f82"),
    "wifesPassbands": ("89ce4dc09e870bbec801725e5699d56f8b44ae02", "bkl046-n11b-wifes-passabande-20261209",
                       "BKL046-N11B-WiFeS-Passabande-20261209.zip",
                       "cc0d3435a62727a3200a4122be166316a82334f6085f917272398e6b8958c3ad"),
    "areaCorrectedMorphology": ("8d0fc690a14ef9b6a1b56e51d61df4b71518d741", "bkl046-n11b-fondo-morfologia-20261209",
                                "BKL046-N11B-Fondo-Morfologia-20261209.zip",
                                "fd547b758d9cbf74f57b64c8a4f572b0f0e18b93d64c03b18c4e0010a7612880"),
    "disjointExposureTransfer": ("871e560ac9a6c953ba21ae76fa8d480266eed0f1", "bkl046-n11b-morfologia-transfer-20261209",
                                 "BKL046-N11B-Morfologia-Transfer-20261209.zip",
                                 "696f63309e0d04291f50bcc2e8d55a618032a7a7701dc274470dea8d53d4d41d"),
}


def verify_findings(studies):
    if any(row["scientificClosure"] or row["nativeExecutions"] != 0 for row in studies.values()):
        raise ValueError("Unexpected scientific promotion")
    mosaic = studies["mosaic"]
    if (not mosaic["identicalUniqueExposureRoster"] or mosaic["newIndependentExposures"]
            or len(mosaic["exposures"]) != 4 or len(mosaic["cards"]) != 8):
        raise ValueError("Mosaic provenance differs")
    coverage = studies["wifesCoverage"]
    if (coverage["actualCubeFootprintsChecked"] or coverage["completeArchiveSearch"]
            or sum(row["publishedPointings"] for row in coverage["tables"].values()) != 83
            or sum(row["pointingsPotentiallyIntersectingRadius5Arcsec"] for row in coverage["tables"].values()) != 1):
        raise ValueError("WiFeS coverage scope differs")
    spectrum = studies["wifesPassbands"]
    corrected = studies["areaCorrectedMorphology"]["areaCorrectedColorTest"]
    if (spectrum["matchedApertureSpectra"] or spectrum["backgroundOriginEstablished"]
            or spectrum["aperturesBelowSampledMixtureUpper"] or spectrum["apertures"] != 87
            or (corrected["f658nPositive"], corrected["f658nNonpositive"], corrected["f660nPositive"]) != (40, 47, 87)
            or corrected["includingPureDoublet"]["compatibleApertures"]):
        raise ValueError("Bandpass comparison scope differs")
    transfer = studies["disjointExposureTransfer"]
    scenarios = {(row["band"], row["trainingSeconds"], row["testSeconds"]): row for row in transfer["transfers"]}
    if (len(transfer["frozenExposures"]) != 8 or transfer["gridApertures"] != 87 or not transfer["sameVisits"]
            or transfer["spatialControlsAreIndependentObservations"] or len(transfer["shiftsEastNorthArcsec"]) != 17
            or set(scenarios) != {(band, a, b) for band in ("f658n", "f660n") for a, b in ((348, 465), (465, 348))}):
        raise ValueError("Exposure transfer scope differs")
    for (band, _, _), scenario in scenarios.items():
        if len(scenario["comparisons"]) != 4:
            raise ValueError("Template test coverage differs")
        for item in scenario["comparisons"]:
            aligned, *shifted = item["metricsInShiftOrder"]
            rank = 1 + sum(row["meanRms"] < aligned["meanRms"] for row in shifted)
            if len(shifted) != 16 or rank != item["alignedRmsRankAmong17"]:
                raise ValueError("Shift rank differs")
            if band == "f660n" and (rank != 1 or item["alignedQuadrantsImproved"] != 4):
                raise ValueError("F660N transfer differs")
            if band == "f658n" and not 7 <= rank <= 10:
                raise ValueError("F658N control differs")


def main(output):
    helper = Path(__file__).resolve().parents[1] / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Predecessor verifier differs")
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ("gh", "fetch", "encode", "sha"))
    chain = [PARENT, *(value[0] for value in STUDIES.values())]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for earlier, relation in zip(chain[:-1], pool.map(gh, (f"compare/{a}...{b}" for a, b in zip(chain[:-1], chain[1:], strict=True))), strict=True):
            if relation["status"] != "ahead" or relation["merge_base_commit"]["sha"] != earlier:
                raise ValueError("Study history differs")
        jobs = [(PARENT, f"docs/project/bkl046-rendiconto-v440/finali/{name}", PARENT_ARCHIVE, name)
                for name in ("conoscenza-v440.json", "rendiconto-v440.json")]
        jobs.extend((commit, f"docs/project/{path}/riscontro.json", (archive, pin), "riscontro.json")
                    for commit, path, archive, pin in STUDIES.values())
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger = (json.loads(row[1]) for row in sources[:2])
    if (ledger["knowledgeSha256"] != sha(sources[0][1])
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]):
        raise ValueError("Predecessor scope differs")
    studies = {label: json.loads(row[1]) for label, row in zip(STUDIES, sources[2:], strict=True)}
    verify_findings(studies)
    evidence = {"sources": dict(zip(STUDIES, (row[2] for row in sources[2:]), strict=True)),
                "predecessors": [row[2] for row in sources[:2]], "studies": studies,
                "matchedCubesObtained": False, "nativeExecutions": 0, "scientificClosure": False}
    axes = [dict(row, additionalEvidenceV441=evidence) if row["id"] == "DIFFUSE_BACKGROUND/2" else row
            for row in ledger["axes"]]
    if sum("additionalEvidenceV441" in row for row in axes) != 1 or not all(row["open"] for row in axes):
        raise ValueError("Unexpected scientific-axis status")
    kb = encode(dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V441", baseVersion=440,
                     parentSha256=sha(sources[0][1]), incrementV441=evidence))
    report = encode(dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V441", previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV441=evidence))
    output.mkdir()
    (output / "conoscenza-v441.json").write_bytes(kb)
    (output / "rendiconto-v441.json").write_bytes(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
