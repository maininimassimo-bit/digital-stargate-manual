"""Consolidate v370 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "9554db3aa21fe6e97cac345c54996e13f6c328a0f67a581841ded12c636ef378"
PARENT = ("c071f570cd9d6f10270adc2c03f96227f364ff79560175677d9ac2dd1bf6636c",
          "0912203bafa2055acc992635afbc4dcb191715851b94b88940b761f2dd769e55")
COVERAGE = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()


def load(root):
    raw = (root/"fonti.json").read_bytes()
    require(sha(raw)==PIN, "Source manifest changed")
    manifest = json.loads(raw)
    pins = {}
    content = {}
    for entry in manifest["files"]:
        file = entry["file"]
        raw = (root/"fonti"/file).read_bytes()
        blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        require(file not in pins and (len(raw),sha(raw),blob)==(entry["bytes"],entry["sha256"],entry["gitBlob"]), file)
        pins[file] = entry
        content[file] = raw
    lineage = manifest["lineage"]
    require(len(pins)==32 and len(lineage)==7 and len(manifest["archives"])==7, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==7 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v369/")), "Archive verification")
    return manifest, pins, content


def science(content):
    docs = {}
    stems = ("diffuse-calibration-pairings", "m20-wide-dq-coverage", "m20-2019-dq-cohort",
             "m20-sky-detector-dq", "m20-sky-background-prediction", "m20-sky-background-protection",
             "m20-shassa-training-mask")
    for stem in stems:
        path = "ztf-"+stem+"-20261209/riscontro.json"
        raw = content[path]
        entry = json.loads(raw)
        require(entry["nativeExecutions"] == entry["scientificClosures"] == 0, path)
        docs[stem] = (entry,sha(raw))
    repeat, wide, held, sky, fit, controlled, external = (docs[stem][0] for stem in stems)

    pairing_counts = [count for row in repeat["matchings"] for count in row["aboveTenPercentCountsByPair"]]
    require(repeat["cells"] == 999 and repeat["priorScoresAndCalibrationRatiosReproduced"]
            and pairing_counts == [14,16,16,15,10,16], "Orion calibration pairing")
    require(wide["baselineExact"] and wide["sameVisitRoster"] and len(wide["overlapIdentity"]) == 4, "M20 wider custody")
    narrow_cells, wide_cells = (wide[key]["coverage"]["fullyCoveredCells"] for key in ("narrow1000","wide1800"))
    primary_support = [wide[key]["primary"]["commonCells"] for key in ("narrow1000","wide1800")]
    require((narrow_cells,wide_cells,primary_support) == (168,624,[0,0])
            and wide["wide1800"]["sensitivity"][0]["commonCells"] == 42, "M20 wider coverage")
    require(held["candidateCount"] == len(held["allCombinations"]) == 210 and held["eligibleByDqCount"] == 0
            and held["bestByDQ"]["dqCells"] == 34 and not held["primary"]["modelFitted"]
            and not held["selectionUsesPixelIntensities"], "M20 independent visit screening")

    require(sky["detectorBaselineExact"] and not sky["backgroundModelFitted"], "Stage separation")
    axes = sky["detectorAndSkyCommon"]
    det = [x["cellsPassing"] for x in axes["detector"]["rules"]]
    cel = [x["cellsPassing"] for x in axes["sky"]["rules"]]
    require(axes["sky"]["cells"] == axes["detector"]["cells"] == 624 and det == [0,624] and cel == [154,624]
            and sky["skyStrictSectorCounts"] == [42,31,34,47]
            and sky["maxWcsRoundTripPx"] < 1e-8, "Sky mask diagnostic")
    require(fit["cells"] == controlled["cells"] == external["cells"] == 154
            and fit["sectorCounts"] == sky["skyStrictSectorCounts"] and fit["skyTilesReproduced"]
            and not fit["detectorGainQualified"], "Fixed sky support")

    def wins(metric, lower, reference):
        return sum(a<b for row in fit["pairs"] for a,b in
                   zip(row["models"][lower][metric],row["models"][reference][metric],strict=True))

    prediction = {metric: [wins(metric,"affine","constant"),wins(metric,"quadratic","affine")]
                  for metric in ("p90HeldRawDN","p90HeldNormalizedDN")}
    require(all(v == [6,5] for v in prediction.values()), "Prediction by sector")
    response = {}
    for model in ("constant","affine","quadratic"):
        response[model] = {}
        for location in ("center","offset"):
            arms = [row["models"][model]["injectionResponse"][location] for row in fit["pairs"]]
            require(all(r["withinTenPercent"] == (location == "offset") for r in arms), "Flux criterion")
            response[model][location] = [r["retainedFraction"] for r in arms]
    grid = controlled["cases"]
    require(len(grid) == 54 and controlled["unmaskedBaselineExact"] and controlled["testCellsNeverRemoved"]
            and sum(x["passesBothPairsFlux"] for x in grid) == 53
            and sum(x["passesBothCriteria"] for x in grid) == 25, "Known-mask interventions")
    require(external["distinctShassaReferencePixels"] == 154 and external["archiveReferenceBytesExact"]
            and external["referenceBandUsedForMaskOnly"], "SHASSA reference")
    arms = [case for mask in external["masks"] for case in mask["cases"]]
    central = [row["retainedFraction"] for case in arms if case["position"]=="center" for row in case["pairs"]]
    good = [case for case in arms if case["passesBothCriteria"]]
    require(len(arms) == 36 and max(central) < .9 and len(good) == 2
            and all(x["position"] == "offset" for x in good), "SHASSA held response")
    return dict(reportPins={stem:digest for stem,(_,digest) in docs.items()},
                orion=dict(cells=999,dependentCalibrationComparisons=96,aboveThreshold=sum(pairing_counts)),
                m20Detector=dict(cellsNarrow=narrow_cells,cellsWide=wide_cells,strictCoverage=primary_support,
                                 independent2019Checked=210,bestDqCells2019=34,eligible2019=0),
                skyRouting=dict(strictSkyCells=154,sectorCounts=fit["sectorCounts"],
                                diagnosticIgnoringSourceFlagsDetectorCells=624,productionMaskRuleChanged=False),
                skyPrediction=dict(p90Improvements=prediction,unmaskedFlux=response,
                                  injectedFootprintConfigurations=54,knownMaskFluxPasses=53,knownMaskJointPasses=25,
                                  shassaConfigurations=36,shassaJointPasses=2,shassaCentralFluxRange=[min(central),max(central)]),
                detectorGainQualified=False, productionQualified=False, nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v369/conoscenza-v369.json"]
    r_raw = content["v369/rendiconto-v369.json"]
    require((sha(k_raw),sha(r_raw))==PARENT,"v369 file pins")
    k,r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V369" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V369"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"],"v369 state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "DIFFUSE_BACKGROUND/1": dict(evidence="skyPrediction", note="Central diffuse injection remains below tolerance when the mask is defined from independent SHASSA H-alpha. Use an independent higher-resolution morphology or a frozen support-safety rule, then repeat in independent observations."),
        "DIFFUSE_BACKGROUND/2": dict(evidence="orion, m20Detector, skyRouting", note="M20 2018 and 2019 lack detector-coordinate support. Sky-coordinate support can test prediction but cannot certify detector gain. Qualify an independent same-pixel cohort and the instrument calibration separately."),
        "DIFFUSE_BACKGROUND/3": dict(evidence="skyPrediction", note="Held-sector background P90 and flux retention diverge. Document failure by position and model under separate prediction and flux tolerances before any native test."),
    }
    axes = []
    for row in r["axes"]:
        note = notes.get(row["id"])
        axes.append(dict(row,additionalEvidenceV370=dict(note,statusChanged=False)) if note else row)
    require(sum("additionalEvidenceV370" in row for row in axes)==len(notes),"Source-to-axis binding")
    evidence = dict(science=science(content), sourceManifestSha256=PIN,
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=7),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=7, axes=list(notes))
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V370",baseVersion=369,parentSha256=sha(k_raw),
                     incrementV370=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V370",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV370=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV370"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v370.json").write_bytes(data)
    (output/"rendiconto-v370.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))

