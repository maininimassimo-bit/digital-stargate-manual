"""Reconcile the five Orion ACS results across GitHub and physical archives."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PARENT = "a19a19d534ae402fd5447f557d39e08dc329482c"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v442-WFPC2-N11B-20261209.zip",
                  "6c3c020e757d76db7febc3c7452337f4b1661868b3e757c3fa6ebb991595345c")
STUDIES = {
    "strict": ("a7861e55af04a1ea03ce5a2e55ee425d344512c3", "controllo-ccd", "Controllo-CCD",
               "2ce5916767eac1b89110c7484bc9e7daad51259fbdc68c8594017266fe6ce6b2"),
    "mask": ("25de45af0bce880239c1446d7e4df23738f52d64", "dq", "DQ",
             "8abb7b73616d88ae80ee052d849f8752c5d123fd2f53113f64bf913059d96277"),
    "photometry": ("39a35826eeafe939b38e941bb4423c23544461d7", "fotometria-combinata", "Fotometria-Combinata",
                   "43689efccd63ae42e04bac83476a2f4294c854713a8260fa31421410b050d1d0"),
    "transfer": ("7d74faa14557ae9229c7aa2eb39a1e09b6ff3767", "trasferimento-brillanza", "Trasferimento-Brillanza",
                 "4ee52d45435530e13c7283571c2bd0e92aab6bc1dab44e7437f7ab6fc1f6148c"),
    "thirdVisit": ("6695ad30f20c4c79078a2d9354533f8f7720854a", "terza-visita", "Terza-Visita",
                   "4bee6598183de0708c65756edfcf92c6bd99dcc62a2b04cdf06f724393f3bd4e"),
}


def study_job(label, leaf="riscontro.json"):
    commit, remote, archive, pin = STUDIES[label]
    return (commit, f"docs/project/bkl046-orion-f660n-{remote}-20261209/{leaf}",
            (f"BKL046-Orion-F660N-{archive}-20261209.zip", pin), leaf)


def verify_raw(root, name, records, expected):
    folder_name = f"BKL046-Orion-F660N-{name}-20261209-FLC"
    folder = root / folder_name
    names = {row["file"] for row in records}
    if len(names) != expected or {item.name for item in folder.iterdir()} != names:
        raise ValueError(f"FITS roster differs: {folder_name}")
    for row in records:
        source = folder / row["file"]
        if source.stat().st_size != row["bytes"]:
            raise ValueError(f"FITS length differs: {source.name}")
        with source.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError(f"FITS digest differs: {source.name}")
    return {"directoryOnH": folder_name, "fitsVerified": expected, "fullFitsOnKVerified": False,
            "bytesVerified": sum(row["bytes"] for row in records)}


def reconcile(studies):
    values = {label: payload for label, (payload, _) in studies.items()}
    if any(row["scientificClosure"] or row["nativeExecutions"] != 0 for row in values.values()):
        raise ValueError("Unexpected promotion or native execution")
    strict, mask, phot, transfer, third = values.values()
    pins = {label: meta["sha256"] for label, (_, meta) in studies.items()}
    if (mask["sourceReportSha256"] != pins["strict"] or phot["sourceReportSha256"] != pins["strict"]
            or phot["dqDiagnosticSha256"] != pins["mask"]
            or transfer["sourceSha256"]["photometry"] != pins["photometry"]
            or third["sourcePins"]["BKL046-Orion-F660N-Fotometria-Combinata-20261209/riscontro.json"]
            != pins["photometry"]):
        raise ValueError("Scientific evidence lineage differs")
    main = phot["reportByExtraBlurArcsec"]["1"]
    check = third["resultByBlurArcsec"]["1"]
    if (strict["geometryQualifiedApertures"] != 757
            or any(row["retained"] != 0 for row in strict["evaluatedModes"])
            or mask["alternateExposureCleanCoverage"]["retained80Percent"] != 676
            or main["retained80Percent"] != 676 or third["threeVisitGeometryApertures"] != 233
            or third["chipOrders"] != [[2, 1, 2]] or check["retained80Percent"] != 208):
        raise ValueError("Aperture progression or chip sequence differs")
    if (not all(row["bands"]["F660N"]["improvementsOverIdentity"]["spatialOffset"] == 4
                for row in transfer["reports"].values())
            or any(values[label]["localPassbandCalibrated"] for label in ("strict", "photometry", "thirdVisit"))):
        raise ValueError("Transfer finding or calibration scope differs")
    return {"studies": {label: meta for label, (_, meta) in studies.items()},
            "strictRetained": 0, "geometricTwoVisitCount": 757, "photometricTwoVisitCount": 676,
            "geometricThreeVisitCount": 233, "photometricThreeVisitCount": 208,
            "twoVisitRatios": main["equalWeightVisitRatios"], "spatialOffsetBeatsIdentity": 4,
            "chipSequence": third["chipOrders"][0], "threeVisitRatios": check["comparisons"],
            "verifiedLocalPassband": False, "nativeExecutions": 0, "scientificClosure": False}


def main(output):
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ("gh", "fetch", "encode", "sha"))
    chain = [PARENT, *(value[0] for value in STUDIES.values())]
    history = [f"compare/{earlier}...{later}" for earlier, later in zip(chain[:-1], chain[1:], strict=True)]
    jobs = [(PARENT, f"docs/project/bkl046-rendiconto-v442/finali/{name}", PARENT_ARCHIVE, name)
            for name in ("conoscenza-v442.json", "rendiconto-v442.json")]
    jobs.extend(study_job(label) for label in STUDIES)
    jobs.extend(study_job(label, "acquisizione.json") for label in ("strict", "thirdVisit"))
    with ThreadPoolExecutor(max_workers=8) as pool:
        checks = [pool.submit(gh, query) for query in history]
        sources = list(pool.map(fetch, jobs))
        for earlier, check in zip(chain[:-1], checks, strict=True):
            relation = check.result()
            if relation["status"] != "ahead" or relation["merge_base_commit"]["sha"] != earlier:
                raise ValueError("Scientific commits are out of sequence")
        manifests = sources[-2:]
        raw = [pool.submit(verify_raw, tools["H"], name, json.loads(row[1]), expected)
               for name, row, expected in zip(("Controllo-CCD", "Terza-Visita"), manifests, (8, 4), strict=True)]
        raw_receipts = [job.result() | {"manifest": item[2]} for job, item in zip(raw, manifests, strict=True)]
    knowledge, ledger = (json.loads(row[1]) for row in sources[:2])
    if (sha(sources[0][1]) != ledger["knowledgeSha256"] or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]):
        raise ValueError("Parent knowledge binding or completion state differs")
    studies = {label: (json.loads(row[1]), row[2]) for label, row in zip(STUDIES, sources[2:-2], strict=True)}
    for label, manifest in zip(("strict", "thirdVisit"), manifests, strict=True):
        if studies[label][0]["acquisitionSha256"] != manifest[2]["sha256"]:
            raise ValueError("FITS manifest does not match the corresponding result")
    evidence = reconcile(studies) | {"physicalSourceReceipts": raw_receipts,
                                    "predecessors": [row[2] for row in sources[:2]]}
    axes = [dict(row, additionalEvidenceV443=evidence) if row["id"] == "DIFFUSE_BACKGROUND/2" else row
            for row in ledger["axes"]]
    if len(axes) != 25 or not all(row["open"] for row in axes) or sum("additionalEvidenceV443" in row for row in axes) != 1:
        raise ValueError("Scientific ledger axes differ")
    kb = encode(dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V443", baseVersion=442,
                     parentSha256=sha(sources[0][1]), incrementV443=evidence))
    updated = encode(dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V443", previousLedgerSha256=sha(sources[1][1]),
                          knowledgeSha256=sha(kb), axes=axes, reconciliationV443=evidence))
    output.mkdir()
    (output / "conoscenza-v443.json").write_bytes(kb)
    (output / "rendiconto-v443.json").write_bytes(updated)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
