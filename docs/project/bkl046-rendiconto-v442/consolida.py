"""Reconcile independent WFPC2 morphology and the CTIO acquisition target."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile


PARENT = "7c00fce47ab797ee2491fa29c060b79af6a32fa8"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v441-Morfologia-N11B-20261209.zip",
                  "da78daa420e31da1265b1ed7cee1dcf43ef348adc681eb6b73bd7d8a6f5b61e0")
REPORTS = {
    "localModels": ("454bbfb8571862e82e01d7c6ff582ffc3eb74fa9", "bkl046-n11b-morfologia-modelli-20261209",
                    "BKL046-N11B-Morfologia-Modelli-20261209.zip",
                    "d93cad899593e6ea9891c678bcbbde516b38e8e1d5b2473759af07ae29e239ea"),
    "independentWfpc2": ("7da935ba723e8333639c5695418da121e8b8c8fd", "bkl046-n11b-morfologia-wfpc2-20261209",
                         "BKL046-N11B-Morfologia-WFPC2-20261209.zip",
                         "4a17190d7ef0c87783ddf766a15bffd80ab5b5c44512ee655cf19d431bb68242"),
    "ctioNominalSlits": ("7604823c7bdf739bb5a3962a94e915186456fae0", "bkl046-n11b-ctio-echelle-20261209",
                         "BKL046-N11B-CTIO-Echelle-20261209.zip",
                         "993a29244990c61031b3405c003580d8f0bf7dd5a0bc4e1ffb7f188aadf61d58"),
    "pairedWfpc2Filters": ("5ecd0dd52a4f7c6c053e3714d6bf7d1752f54e91", "bkl046-n11b-wfpc2-oiii-20261209",
                           "BKL046-N11B-WFPC2-OIII-20261209.zip",
                           "17fa8575064b13fddf13dac389afb800412e3b0a9f54e80d36f374a76bd81e0c"),
}


def verify_reports(reports):
    if any(row["scientificClosure"] or row["nativeExecutions"] != 0 for row in reports.values()):
        raise ValueError("Unexpected scientific promotion")
    models, wfpc2, ctio, bands = reports.values()
    model_checks = [row for row in models["checks"] if row["band"] == "f660n"]
    if len(model_checks) != 8 or any(
            min(row["models"][key]["meanRms"] for key in ("planeShift", "planeBlur", "planeShiftBlur"))
            <= row["models"]["planeIntensity"]["meanRms"] for row in model_checks):
        raise ValueError("Local-model comparison differs")
    if (wfpc2["priorIndependentWfpc2Visits"] != 1
            or sum(wfpc2["matchedGridAperturesByQuadrant"]) != 77
            or min(wfpc2["matchedGridAperturesByQuadrant"]) >= 8 or not wfpc2["matchedScienceCenter"]):
        raise ValueError("WFPC2 overlap differs")
    wf_checks = [row for row in wfpc2["checks"] if row["band"] == "f660n"]
    if len(wf_checks) != 16 or any(
            not all(a < b for a, b in zip(row["models"]["planeWFPC2"]["rmsByHeldRegion"],
                                         row["models"]["plane"]["rmsByHeldRegion"], strict=True))
            for row in wf_checks):
        raise ValueError("Independent WFPC2 transfer differs")
    slits = [row for row in ctio["journalEntries"] if row["nominallyIntersectsScienceRadius5"]]
    if (ctio["spectraAcquired"] != 0 or ctio["recordedPointingOrMasksRead"]
            or len(ctio["journalEntries"]) != 9 or len(slits) != 1
            or slits[0]["centralStar"] != "PGMW 3168" or not slits[0]["publicationReportsMultipleCenters"]):
        raise ValueError("CTIO comparison scope differs")
    comparisons = [row for row in bands["checks"] if row["band"] == "f660n"]
    if (bands["absoluteLineFluxesCalibrated"] or len(comparisons) != 32
            or any(row["models"]["F656N"]["meanRms"] >= row["models"]["F502N"]["meanRms"] for row in comparisons)
            or sum(row["models"]["both"]["meanRms"] < row["models"]["F656N"]["meanRms"] for row in comparisons) != 12):
        raise ValueError("Apparent line-morphology comparison differs")


def main(output):
    helper = Path(__file__).resolve().parents[1] / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Predecessor verifier differs")
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ("gh", "fetch", "encode", "sha"))
    chain = [PARENT, *(value[0] for value in REPORTS.values())]
    with ThreadPoolExecutor(max_workers=5) as pool:
        comparisons = (f"compare/{a}...{b}" for a, b in zip(chain[:-1], chain[1:], strict=True))
        for earlier, relation in zip(chain[:-1], pool.map(gh, comparisons), strict=True):
            if relation["status"] != "ahead" or relation["merge_base_commit"]["sha"] != earlier:
                raise ValueError("Study history differs")
        jobs = [(PARENT, f"docs/project/bkl046-rendiconto-v441/finali/{name}", PARENT_ARCHIVE, name)
                for name in ("conoscenza-v441.json", "rendiconto-v441.json")]
        jobs.extend((c, f"docs/project/{p}/riscontro.json", (a, h), "riscontro.json")
                    for c, p, a, h in REPORTS.values())
        commit, path, archive, pin = REPORTS["pairedWfpc2Filters"]
        jobs.append((commit, f"docs/project/{path}/fonti-archiviate.json", (archive, pin), "fonti-archiviate.json"))
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger = (json.loads(row[1]) for row in sources[:2])
    if (ledger["knowledgeSha256"] != sha(sources[0][1])
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]):
        raise ValueError("Predecessor scope differs")
    reports = {label: json.loads(row[1]) for label, row in zip(REPORTS, sources[2:-1], strict=True)}
    verify_reports(reports)
    raw = json.loads(sources[-1][1])
    asset_pins = {item["file"]: item["sha256"] for item in raw["assets"]}
    if raw["copiesVerified"] != 2 or asset_pins != {
            f"{name}_flt.fits": digest for name, digest in reports["pairedWfpc2Filters"]["F502nExposureSha256"].items()}:
        raise ValueError("F502N source roster differs")
    for location in (tools["H"], tools["K"]):
        package = location / raw["archive"]
        if package.stat().st_size != raw["bytes"] or sha(package.read_bytes()) != raw["sha256"]:
            raise ValueError(f"F502N archive differs at {package}")
        with ZipFile(package) as zipped:
            if len(zipped.namelist()) != 2 or {name: sha(zipped.read(name)) for name in zipped.namelist()} != asset_pins:
                raise ValueError(f"Archived FITS differ at {package}")
    evidence = {"sources": dict(zip(REPORTS, (row[2] for row in sources[2:-1]), strict=True)),
                "sourceArchive": raw, "sourceArchiveReceipt": sources[-1][2], "reports": reports,
                "predecessors": [row[2] for row in sources[:2]], "nativeExecutions": 0, "scientificClosure": False}
    axes = [dict(row, additionalEvidenceV442=evidence) if row["id"] == "DIFFUSE_BACKGROUND/2" else row
            for row in ledger["axes"]]
    if sum("additionalEvidenceV442" in row for row in axes) != 1 or not all(row["open"] for row in axes):
        raise ValueError("Unexpected scientific-axis status")
    kb = encode(dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V442", baseVersion=441,
                     parentSha256=sha(sources[0][1]), incrementV442=evidence))
    report = encode(dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V442", previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV442=evidence))
    output.mkdir()
    (output / "conoscenza-v442.json").write_bytes(kb)
    (output / "rendiconto-v442.json").write_bytes(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
