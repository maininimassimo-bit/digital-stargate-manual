"""Reconcile the observed N11B control and the exact Drizzle v9 review intake."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
PRIOR = ("fc07a7ac6ecfab4a53f96ebecfd68bc7cd853990", "bkl046-drizzle-provider-scambio-firmato-20261210",
         "BKL046-Drizzle-Provider-Scambio-Firmato-20261210.zip",
         "fe8586c155ba5d2b45c2e7ac268c98bc58ff2bba87658a9eca871285504b6d62")
V9 = ("92b3af2596b340cef0db27a0a3510108eb4c6147", "bkl046-drizzle-descrittore-firmato-20261210",
      "BKL046-Drizzle-Descrittore-Firmato-20261210.zip",
      "7ca76a6c09460217b02207e295062514b469c06d3942408da03bd71c8cff1a97")
REVIEW = ("93d3570596ca9c9d41fcf9444f7223e6027ab51b", "bkl046-drizzle-dossier-revisione-v9-20261210",
          "BKL046-Drizzle-Dossier-Revisione-v9-20261210.zip",
          "80dd6d5ce45177d583a783afd6ed8195a8bf06ceeb7607c2d5eef104545e4b39")


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def verified(source, leaf):
        commit, remote, archive, pin = source
        _, raw, provenance = api["fetch"](
            (commit, f"docs/project/{remote}/{leaf}", (archive, pin), leaf.split("/")[-1])
        )
        return json.loads(raw), provenance

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = ((PRIOR, "finali/rendiconto-v505.json"), (PRIOR, "finali/conoscenza-v505.json"),
                (V9, "riscontro.json"), (REVIEW, "riscontro-remoto.json"))
        results = [pool.submit(verified, *job) for job in jobs]
        (ledger, ledger_ref), (knowledge, knowledge_ref), (v9, candidate_ref), (_, review_ref) = [
            result.result() for result in results
        ]
    if (ledger["knowledgeSha256"] != knowledge_ref["sha256"] or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    exact = (ROOT / "riscontro-H.json").read_bytes()
    if exact != (ROOT / "riscontro-K.json").read_bytes():
        raise ValueError("Physical H and K reports differ")
    report = json.loads(exact)
    if report["schema"] != "BKL046_N11B_DRIZZLE_RELATIVE_WEIGHTS_NOISE_V1" or len(report["cases"]) != 8:
        raise ValueError("Unexpected science report")
    cases = report["cases"]
    variants = [row[label] for row in cases for label in ("nominal", "reversed")]
    ratios = [row["projected"]["std"] / row["outputDiagonal"]["std"] for row in variants]
    reversals = [row["projectedPaired"]["signReversed"] for row in cases]
    moves = [row["projectedPaired"]["changePp"] for row in cases]
    evidence = {"n11bReportSha256": sha256(exact).hexdigest(),
                "selectedConfigurations": len(report["cases"]), "drawsEach": report["draws"],
                "projectedToDiagonalStandardDeviationRange": [min(ratios), max(ratios)],
                "projectedContrastIntervalsContainingZero": sum(row["projected"]["p05"] <= 0 <= row["projected"]["p95"]
                                                               for row in variants),
                "pairedSignReversalCountRange": [min(reversals), max(reversals)],
                "pairedChangeNegativeIntervals": sum(row["p95"] < 0 for row in moves),
                "scope": "Conditional ACS input ERR propagation on a preselected N11B source",
                "drizzleV9SubjectSha256": v9["subjectSha256"], "drizzleV9ArchiveSha256": v9["candidateSha256"],
                "drizzleV9Candidate": candidate_ref, "drizzleV9ReviewIntake": review_ref,
                "nativeExecutions": 0, "scientificClosures": 0}
    for row in ledger["axes"]:
        if row["id"] in {"CFA_DITHER_DRIZZLE/3", "VERSION_BACKEND/2"}:
            row["additionalEvidenceV506"] = evidence
            row["nextScientificStepV506"] = (
                "Obtain authentic v9 review and deployment, qualify the protected provider and ask for R4 admission. "
                "The first native check tests only the layout transport and original process supervision."
            )
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V506", baseVersion=505,
                     parentSha256=knowledge_ref["sha256"], incrementV506=evidence)
    content = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V506", previousLedgerSha256=ledger_ref["sha256"],
                  knowledgeSha256=sha256(content).hexdigest(), reconciliationV506=evidence)
    out = ROOT / "finali"
    out.mkdir(exist_ok=True)
    for leaf, raw in (("conoscenza-v506.json", content), ("rendiconto-v506.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(raw)


if __name__ == "__main__":
    main()
