"""Reconcile TV4 and the recovered historical ledger into BKL-046 v364."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(document):
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
            + "\n").encode()


def load_sources(root):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw = {}
    for pin in pins:
        name = pin["name"]
        require(name not in raw and pin["file"] == name + ".json", name)
        data = (root / "fonti" / pin["file"]).read_bytes()
        blob = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require((len(data), digest(data), blob) == (pin["bytes"], pin["sha256"], pin["gitBlob"]), name)
        raw[name] = data
    require(set(raw) == {"knowledge", "ledger", "red", "clear", "bridge"}, "Source coverage")
    return pins, raw


def clear_evidence(clear):
    require(clear["schema"] == "BKL046_TV4_FLAT24_BACKGROUND_TRANSFER_RESULT_V1" and
            clear["distinctSession"] == "2003-02-27", "CLEAR1 session")
    require((clear["fitsVerified"], clear["labelsVerified"]) == (12, 12) and
            clear["reusedPhasesAndPairRotations"], "CLEAR1 verified originals")
    expected = {(run, mode, phase, pair)
                for run in ("BB", "FS") for mode in ("raw", "quadrantOverscan")
                for phase in ((0, 0), (0, .5), (.5, 0), (.5, .5)) for pair in range(3)}
    cases = {(row["run"], row["mode"], tuple(row["phaseYX"]), row["heldPair"]): row
             for row in clear["exposures"]}
    require(len(clear["exposures"]) == len(expected) and cases.keys() == expected, "CLEAR1 cases")

    def summarize(run, mode):
        scope = [case for key, case in cases.items() if key[:2] == (run, mode)]
        refs = [row["metrics"]["allOtherTiles"] for row in scope]
        models = [row["metrics"]["sameSensorRow"] for row in scope]
        results = {}
        for field in ("exceedanceCount", "medianAbsTilePedestalErrorDn"):
            changes = [model[field] - ref[field] for model, ref in zip(models, refs, strict=True)]
            results[field] = dict(lower=sum(v < 0 for v in changes),
                                  equal=sum(v == 0 for v in changes), higher=sum(v > 0 for v in changes))
        return results

    return {f"{run}/{mode}": summarize(run, mode)
            for run in ("BB", "FS") for mode in ("raw", "quadrantOverscan")}


def main(root, output):
    pins, raw = load_sources(root)
    knowledge, ledger, red, clear, bridge = (json.loads(raw[name])
                                             for name in ("knowledge", "ledger", "red", "clear", "bridge"))
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V363" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V363", "Prior versions")
    require(digest(raw["knowledge"]) == ledger["knowledgeSha256"], "Prior knowledge binding")
    require(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "Coverage")
    require(len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19, "Open axes and criteria")
    require(not knowledge["finalKnowledgeAccepted"] and not ledger["finalKnowledgeAccepted"] and
            not ledger["completeGithubTransferVerified"], "Prior acceptance state")
    axis_ids = {"NOISE_FLUX/3", "DIFFUSE_BACKGROUND/2"}
    require(axis_ids <= {row["id"] for row in ledger["axes"]}, "TV4 axis binding")

    require(red["schema"] == "BKL046_TV4_RED_HELD_SPATIAL_SENSITIVITY_RESULT_V1" and
            red["scenarios"] == 128 and red["heldFlatPairs"] == 2 and
            not any(row["dominates"] for row in red["summary"].values()), "RED sensitivity")
    red_rows = [case for case in red["cases"] if case["candidate"] == "sameSensorRow"]
    observed = [row["exceedanceCountDelta"] for row in red_rows]
    row_counts = dict(lower=sum(v < 0 for v in observed), equal=sum(v == 0 for v in observed),
                      higher=sum(v > 0 for v in observed))
    require(len(red_rows) == 128 and row_counts == dict(lower=90, equal=5, higher=33), "RED row result")
    clear_counts = clear_evidence(clear)
    require(clear_counts["BB/quadrantOverscan"] == {
        "exceedanceCount": dict(lower=3, equal=0, higher=9),
        "medianAbsTilePedestalErrorDn": dict(lower=12, equal=0, higher=0)}, "CLEAR1 BB overscan")
    require(clear_counts["FS/quadrantOverscan"]["exceedanceCount"] ==
            dict(lower=10, equal=2, higher=0), "CLEAR1 FS overscan")

    require(bridge["schema"] == "BKL046_HISTORIC_LEDGER_BRIDGE_V1" and
            bridge["status"] == "EXACT_ORIGINAL_VERIFIED", "Historical bridge")
    require([(r["from"], r["to"]) for r in bridge["links"]] ==
            [(70, 69), (71, 70), (72, 71), (74, 72)] and
            bridge["links"][-1]["sha256"] == bridge["v72OriginalSha256"], "Historical links")
    require(bridge["summary"] == dict(archivedMembers=316, embeddedMembers=794,
                                     verifiedArchives=20, verifiedNotes=20), "Historical readback")
    for report in (red, clear):
        require(report["nativeExecutions"] == report["scientificClosures"] == 0, "Evidence scope")
    require(bridge["nativeTrialsStarted"] == bridge["scientificClosuresAdded"] == 0, "Archive scope")

    evidence = dict(
        tv4Background=dict(axes=sorted(axis_ids), redHeldScenarios=128,
            redSameRowThresholdChanges=row_counts, redUniversalDominance=False,
            clearSession=clear["distinctSession"], clearFits=12, clearSameRowChanges=clear_counts,
            nominalCoverageQualified=False, singleTransferRuleQualified=False,
            remainingCheck="Independent original acquisitions with matched conditions and a frozen "
                           "uncertainty analysis before scientific closure."),
        historicalCustody=dict(exactV72Sha256=bridge["v72OriginalSha256"],
            verifiedLinks=bridge["links"], readback=bridge["summary"],
            completeGithubTransferVerified=False),
    )
    next_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V364", baseVersion=363,
                          parentSha256=digest(raw["knowledge"]), incrementV364=evidence,
                          sourcePinsV364=pins)
    data = encode(next_knowledge)
    next_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V364",
                       knowledgeSha256=digest(data), previousLedgerSha256=digest(raw["ledger"]),
                       reconciliationV364=dict(allScientificAxesPreserved=True,
                                               allOwnerCriteriaPreserved=True,
                                               evidence=evidence, sourcePins=pins))
    for key in ledger.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        require(next_ledger[key] == ledger[key], key)
    output.mkdir()
    (output / "conoscenza-v364.json").write_bytes(data)
    (output / "rendiconto-v364.json").write_bytes(encode(next_ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
