"""Reconcile BKL-046 omission, diffuse-background and historical transfer evidence."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "9b1945fd754543f132107cdfbdea923926df862d9b9d71a82aa975c9a84987c5"
LINKS = {
    "CFA_DITHER_DRIZZLE/3": ["cfaOmissions"],
    "CFA_DITHER_DRIZZLE/4": ["cfaOmissions"],
    "DIFFUSE_BACKGROUND/1": ["pixelInjection", "heldNightMasks"],
    "DIFFUSE_BACKGROUND/2": ["diffuseGainProjection"],
    "DIFFUSE_BACKGROUND/3": ["pixelInjection", "heldNightMasks"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [
        "cfaOmissions", "diffuseGainProjection", "pixelInjection", "heldNightMasks"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [
        "cfaOmissions", "diffuseGainProjection", "pixelInjection", "heldNightMasks"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [
        "cfaOmissions", "diffuseGainProjection", "pixelInjection", "heldNightMasks"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_06": ["historicalLfs"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_07": ["historicalLfs"],
}
LIMITS = {
    "cfaOmissions": "Require native comparison at common angular scale and independently frozen data, retaining coverage and temporal omissions.",
    "diffuseGainProjection": "Separate physical illumination and detector gain with independently calibrated inputs and native processing.",
    "pixelInjection": "Verify empirical noise, independent morphologies and observed apertures, including low-coverage cases.",
    "heldNightMasks": "Freeze and transfer a data-derived mask rule to independent fields; preserve failures and shared-systematics limits.",
    "historicalLfs": "Confirm Owner destination, audience and purpose; resolve mixed-content rights and verify complete remote byte reconstruction.",
}

def need(condition, message):
    if not condition:
        raise ValueError(message)

def read(path, digest):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == digest, f"Changed bytes: {path.name}")
    return raw

def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()

def sign_changes(rows):
    return sum((row["fullDebayerMinusDirectPoints"] < 0) != (row["omissionDebayerMinusDirectPoints"] < 0)
               for row in rows)

def main(index, input_dir, output):
    sources = json.loads(read(index, INDEX).decode("utf-8-sig"))
    raw = {name: read(input_dir / row["leaf"], row["sha256"]) for name, row in sources.items()}
    for name in ("m8temporal", "ictemporal"):
        raw[name] = gzip.decompress(raw[name])
    data = {n: json.loads(value) for n, value in raw.items() if not n.endswith("Method")}
    ledger, parent = data["ledger"], data["knowledge"]
    need(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V289"
         and parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V289"
         and ledger["knowledgeSha256"] == sources["knowledge"]["sha256"], "Prior knowledge binding differs")
    need(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
         and len(ledger["ownerCriteria"]) == 19
         and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and parent["scientificClosures"] == 0 and not parent["finalKnowledgeAccepted"], "Open scope differs")

    spatial, m8, ic, lfs, gain, filament, mask = (
        data[n] for n in ("spatial", "m8temporal", "ictemporal", "lfs", "gain", "filament", "mask"))
    for entry in spatial, m8, ic, gain, filament, mask:
        need(entry["nativeExecutions"] == entry["scientificClosures"] == 0, "Promoted evidence")
    need(m8["pins"]["baseline"] == spatial["pins"]["m8m20"]
         and ic["pins"]["baseline"] == spatial["pins"]["ic1805"]
         and ic["pins"]["temporalImplementation"] == sources["temporalMethod"]["sha256"], "CFA lineage differs")
    need(mask["pins"]["pixelInjectionReport"] == sources["filament"]["sha256"]
         and mask["pins"]["pixelInjectionDriver"] == sources["filamentMethod"]["sha256"]
         and gain["pins"]["acquisition"] == filament["pins"]["acquisition"] == mask["pins"]["acquisition"],
         "ZTF lineage differs")
    need(len(m8["scenarios"]) == 8 and len(ic["scenarios"]) == 20
         and m8["commonSupportAcrossBothRoutesHalvesAndAllScenarios"]
         and ic["commonSupportAcrossBothRoutesHalvesAndAllScenarios"]
         and ic["pairSpecificRequiresStarObservedInBothOmittedExposures"], "Temporal design differs")
    changes = {name: {cal: sign_changes(row["summaryPairSpecificSupport"][cal]["B"]) for cal in "AB"}
               for name, row in (("m8m20", m8), ("ic1805", ic))}
    need(changes == {"m8m20": {"A": 3, "B": 3}, "ic1805": {"A": 6, "B": 5}}, "Blue sign changes differ")
    for field in ("M20", "Orion"):
        need(gain["fields"][field]["cells"] == filament["fields"][field]["commonCells"] ==
             mask["fields"][field]["commonCells"] == {"M20": 56, "Orion": 1187}[field], "ZTF support differs")
    need(mask["maskUsesNoInjectedTruth"] and mask["usesNoHeldNightIntensitiesForMask"]
         and mask["usesCommonDqFromAllNights"] and filament["injectedIntoOriginalScienceSamplesBeforeCellMedian"]
         and not gain["independentIlluminationCalibration"] and not gain["measuredDetectorGain"], "Scope lost")
    need(all(row["heldNightPerturbationControlPassed"] for row in mask["fields"].values()), "Controls absent")
    need((lfs["verifiedDirectMembers"], lfs["expectedDirectMembers"], lfs["verifiedNestedOccurrences"],
          lfs["expectedNestedOccurrences"], lfs["requests"], lfs["objectNotReturned"], lfs["bytesVerified"]) ==
         (22, 32, 64, 69, 28, 28, 0) and not lfs["fullGithubTransferVerified"] and not lfs["publisherInvoked"],
         "Delivery scope differs")

    evidence = {
        "cfaOmissions": dict(sources=[sources[n] for n in ("spatial", "m8temporal", "ictemporal")],
                             blueSignChanges=changes, allOmissionCommonSupport={
                                 n: row["summary"] for n, row in (("m8m20", m8), ("ic1805", ic))},
                             independentExposurePopulationInferred=False),
        "diffuseGainProjection": dict(sources=[sources["gain"]], diagonalScaleCases={
            field: {scale: row["grid"][scale]["observedLevels"]["nightAffine"]
                    for scale in ("512px/45deg", "8192px/45deg")} for field, row in gain["fields"].items()},
            measuredGain=False),
        "pixelInjection": dict(sources=[sources["filament"]], broadCenter4Dn={
            field: dict(coverage=row["cases"]["commonCenter/160px"]["templateApertureFluxFractionCovered"],
                        ratios=row["cases"]["commonCenter/160px"]["amplitudes"]["4"]["affineAllCells"]["fluxRatioByNight"])
            for field, row in filament["fields"].items()}, empiricalInputMasks=True, injectedMorphology=True),
        "heldNightMasks": dict(sources=[sources["mask"]], policy=mask["policy"], broadCenter4Dn={
            field: row["cases"]["commonCenter/160px"]["4"] for field, row in mask["fields"].items()},
            usesHeldNightDq=True, transfersToIndependentField=False),
        "historicalLfs": dict(sources=[sources["lfs"]], partialReadback=lfs,
                              authenticatedDistributionDecisionVerified=False, exactRemoteReconstruction=False),
    }
    linked = set()
    for row in (*ledger["axes"], *ledger["ownerCriteria"]):
        criterion = row["id"]
        if criterion in LINKS:
            linked.add(criterion)
            row["additionalEvidenceV290"] = dict(references=LINKS[criterion], statusChanged=False,
                                                 requiredWork=[LIMITS[k] for k in LINKS[criterion]])
    need(linked == set(LINKS), "Unresolved criteria links")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V290", baseVersion=parent["baseVersion"],
                            delivery=parent["delivery"], parentSha256=sources["knowledge"]["sha256"],
                            additions=evidence, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V290", previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV290=dict(sources=sources, criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name, payload in (("conoscenza-v290.json", knowledge), ("rendiconto-v290.json", encode(ledger))):
        with (output / name).open("xb") as writer:
            writer.write(payload)
        print(name, sha256(payload).hexdigest())

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
