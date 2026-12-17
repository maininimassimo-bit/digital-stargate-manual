"""Reconcile the archived HLA visit inventory into the BKL-046 ledger."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile


PARENT = "bbb48da74ef5c2d8f1bf9da58b91af0377eacf00"
STUDY = "fd0f38329d151b6caef6ffb0df2a5af340c23575"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v439-Fondo-Coppie-20261209.zip",
                  "7a9ad6ecff9f2a492d11fa9f073cef373bd4f28afe50a425774c966ec805825e")
STUDY_ARCHIVE = ("BKL046-N11B-Ricerca-Visite-F660N-20261209.zip",
                 "12cf8f085bbd2ad6e05b4ad7a25f25d15aba3bbe6526cea27eada585a4b3e2b0")
STUDY_DIR = "docs/project/bkl046-n11b-ricerca-visite-f660n-20261209"


def main(output):
    helper = Path(__file__).resolve().parents[1] / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Predecessor verifier differs")
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ("gh", "fetch", "encode", "sha"))
    relation = gh(f"compare/{PARENT}...{STUDY}")
    if relation["status"] != "ahead" or relation["merge_base_commit"]["sha"] != PARENT:
        raise ValueError("Study history differs")
    jobs = [(PARENT, f"docs/project/bkl046-rendiconto-v439/finali/{name}", PARENT_ARCHIVE, name)
            for name in ("conoscenza-v439.json", "rendiconto-v439.json")]
    jobs.extend((STUDY, f"{STUDY_DIR}/{name}", STUDY_ARCHIVE, name)
                for name in ("riscontro.json", "fonti-archiviate.json"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, archive = (json.loads(row[1]) for row in sources)
    if (ledger["knowledgeSha256"] != sha(sources[0][1])
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]):
        raise ValueError("Predecessor scope differs")
    if (study["protocol"] != "BKL046_N11B_F660N_HLA_GEOMETRIC_VISIT_INVENTORY_V1"
            or study["testedGridCenters"] != 87 or study["dqMaskCoverageVerified"]
            or study["additionalLevel2VisitsWithinOneArcsecOfAnyCenter"]
            or study["nativeExecutions"] != 0 or study["scientificClosure"]):
        raise ValueError("Inventory scope differs")
    if [(row["sizeDegrees"], row["returnedRows"]) for row in study["queries"]] != [(0.018, 30), (0.15, 111)]:
        raise ValueError("Query coverage differs")
    candidates = study["queries"][1]["f660n"]
    visits = {row["visit"]: row for row in candidates if row["level"] == 2}
    if len(candidates) != 8 or set(visits) != {"01", "02", "03", "04", "05", "06"}:
        raise ValueError("Visit inventory differs")
    usable = [row["visit"] for row in visits.values()
              if row["centerInsideNominalFootprint"] or row["gridCentersInsideNominalFootprint"]]
    if sorted(usable) != ["01", "02"] or not all(visits[visit]["previouslyUsedVisit"] for visit in usable):
        raise ValueError("Independent visits differ")
    basename = "BKL046-N11B-Ricerca-Visite-F660N-20261209-fonti.zip"
    if archive["archive"] != basename or archive["copies"] != 2:
        raise ValueError("Source archive receipt differs")
    source_files = ("hla-acs-0018.xml", "hla-acs-015.xml")
    for volume in (tools["H"], tools["K"]):
        path = volume / basename
        if sha(path.read_bytes()) != archive["sha256"].lower():
            raise ValueError(f"Source archive differs at {path}")
        with ZipFile(path) as zipped:
            for name, query in zip(source_files, study["queries"], strict=True):
                matches = [item for item in zipped.namelist() if Path(item).name == name]
                if len(matches) != 1 or sha(zipped.read(matches[0])) != query["responseSha256"]:
                    raise ValueError(f"Archived XML differs for {name}")
    evidence = {"sources": [row[2] for row in sources[2:]], "predecessors": [row[2] for row in sources[:2]],
                "rawSourceArchive": archive, "n11bHlaVisitInventory": study,
                "additionalIndependentVisitsInReturnedCoverage": 0, "nativeExecutions": 0,
                "scientificClosure": False}
    axes = [dict(row, additionalEvidenceV440=evidence) if row["id"] == "DIFFUSE_BACKGROUND/2" else row
            for row in ledger["axes"]]
    if sum("additionalEvidenceV440" in row for row in axes) != 1 or not all(row["open"] for row in axes):
        raise ValueError("Unexpected scientific-axis status")
    kb = encode(dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V440", baseVersion=439,
                     parentSha256=sha(sources[0][1]), incrementV440=evidence))
    report = encode(dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V440", previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV440=evidence))
    output.mkdir()
    (output / "conoscenza-v440.json").write_bytes(kb)
    (output / "rendiconto-v440.json").write_bytes(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
