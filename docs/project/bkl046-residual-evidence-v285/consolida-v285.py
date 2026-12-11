"""Consolidate ZTF calibration and photometry controls without promoting scientific states."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "21487e523b68c68b7727e1d931db518f7a38b9ff0376728848847b715009f92c"
CAL = "ztfCrossedInstrumentCalibration"
PHOT = "ztfZubercalPs1Color"
TRANSFER = "ztfHeldOutSpatialTransfer"
FINDINGS = [CAL, PHOT, TRANSFER]
LINKS = {
    "DIFFUSE_BACKGROUND/2": [CAL],
    "FILTER_COLOR/4": [PHOT, TRANSFER],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": FINDINGS,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": FINDINGS,
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": FINDINGS,
}


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return json.loads(raw)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def limits(values):
    return [min(values), max(values)]


def validate_parent(ledger, knowledge, sources):
    need(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
         and len(ledger["ownerCriteria"]) == 19
         and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and not knowledge["finalKnowledgeAccepted"] and not knowledge["scientificClosures"]
         and ledger["knowledgeSha256"] == sources["knowledge"]["sha256"], "Unexpected parent scope")


def derive(inputs, sources):
    spatial, crossed, starflat, zuber, colors, linear, quadratic = (
        inputs[key] for key in ("spatial", "crossed", "starflat", "zubercal", "color", "linear", "quadratic")
    )
    need(all(row["nativeExecutions"] == row["scientificClosures"] == 0 for row in inputs.values()),
         "Offline results have been promoted")
    need(spatial["oldGlobalReportReplayExact"] and crossed["sameNightMatchedReportReplayExact"]
         and crossed["calibrationPairsPerField"] == 16 and not crossed["fullPipelineRerun"],
         "Calibration scope differs")
    calibration = {}
    counts = {"Orion": 1188, "M20": 60}
    for field in counts:
        base, extended = spatial["fields"][field], crossed["fields"][field]
        need(base["commonCells"] == extended["commonCells"] == counts[field], "Calibration sample differs")
        rows = extended["summaries"]
        calibration[field] = dict(commonCells=counts[field], nightPairs=len(rows),
            largestCenteredChangeRelativeP90=max(r["crossedMaximumRatio"] for r in rows),
            largestGlobalMedianChangeDn=max(r["maximumGlobalMedianChangeDn"] for r in rows),
            perMapP90MaximumRangeDn={
                key: limits([r["maximumCenteredChangeVaryOneMapP90Dn"][key] for r in rows])
                for key in ("bias", "flat")
            })
    need(starflat["cid"] == 28025 and len(starflat["orionLogs"]) == starflat["m20ConfirmedCcd08Logs"] == 4
         and all(r["names"] == [starflat["expectedBasename"]] for r in starflat["orionLogs"].values())
         and not starflat["publishedProductConfirmed"] and not starflat["independentFullFitsCompared"],
         "Starflat availability scope differs")
    old, color = {}, {}
    median_improved = dispersion_improved = 0
    for field in counts:
        z = zuber["fields"][field]
        pairs = z["pairs"]
        need(len(pairs) == 6 and len(z["visits"]) == 4 and not z["unavailableArchiveCatalogues"],
             "Observed Zubercal cohort differs")
        median_improved += sum(abs(r["zubercal"]["medianMmag"]) < abs(r["archive"]["medianMmag"]) for r in pairs)
        dispersion_improved += sum(r["zubercal"]["p90AbsCenteredMmag"] < r["archive"]["p90AbsCenteredMmag"] for r in pairs)
        old[field] = dict(commonStars=limits([r["commonSameSector"] for r in pairs]), pairs=len(pairs))
        samples = colors["fields"][field]["pairs"]
        need(len(samples) == 6 and all(r["status"] == "MEASURED" for r in samples), "Color cohort differs")
        color[field] = dict(
            ps1Stars=limits([r["validPs1Colors"] for r in samples]),
            lowerCenteredP90=sum(r["residualAfter"]["p90AbsCenteredMmag"] <
                                 r["residualBefore"]["p90AbsCenteredMmag"] for r in samples),
            severeM20Contrast=next((r for r in samples if r["first"] == "20180622292558"
                                   and r["second"] == "20180708267083"), None),
        )
    need(colors["conditionOnSameSourcesBeforeAfter"] and median_improved == 11 and dispersion_improved == 7,
         "Photometry verdict differs")
    transfer = {}
    need(linear["commonAcrossAllFourNights"] and quadratic["matchedOriginalFoldMetrics"], "Holdout scope differs")
    for field in counts:
        first, second = linear["fields"][field], quadratic["fields"][field]
        need(first["commonStars"] == second["commonStars"], "Holdout common sample differs")
        transfer[field] = dict(commonStars=first["commonStars"], comparisons={})
        for mode, value in second["scenarios"].items():
            summary = value["summary"]
            fixed = summary["fixedMedianP90Mmag"]
            need(fixed["constant"] <= fixed["quadraticPosition"] and
                 fixed["constant"] <= summary["nestedMedianP90Mmag"], "Holdout scope differs")
            transfer[field]["comparisons"][mode] = summary
    return {
        CAL: dict(sources=[sources[k] for k in ("spatial", "crossed", "starflat")],
                  measurements=calibration, starflatNominalCid=starflat["cid"],
                  independentStarflatPixelsAvailable=False, independentDoseMeasured=False),
        PHOT: dict(sources=[sources[k] for k in ("zubercal", "color")], pairedSample=old,
                   medianCloserToZeroPairs=median_improved, lowerP90Pairs=dispersion_improved,
                   afterPs1Color=color, sameOriginalDetections=True),
        TRANSFER: dict(sources=[sources[k] for k in ("linear", "quadratic")], fields=transfer,
                       absoluteZeropointPredicted=False, sharedNightsAndStars=True),
    }


def main(index, input_dir, output):
    sources = pinned(index, INDEX)
    data = {n: pinned(input_dir / f"{n}.json", item["sha256"]) for n, item in sources.items()}
    ledger, parent = data.pop("ledger"), data.pop("knowledge")
    validate_parent(ledger, parent, sources)
    findings = derive(data, sources)
    linked = set()
    for rows in (ledger["axes"], ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                linked.add(row["id"])
                row["additionalEvidenceV285"] = dict(references=LINKS[row["id"]], statusChanged=False)
    need(linked == set(LINKS), "Missing criterion link")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V285",
                            baseVersion=parent["baseVersion"], delivery=parent["delivery"],
                            parentSha256=sources["knowledge"]["sha256"],
                            additions=findings, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V285",
                  previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV285=dict(sources=sources, findings=findings, criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name, raw in (("conoscenza-v285.json", knowledge), ("rendiconto-v285.json", encode(ledger))):
        with (output / name).open("xb") as writer:
            writer.write(raw)
        print(name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
