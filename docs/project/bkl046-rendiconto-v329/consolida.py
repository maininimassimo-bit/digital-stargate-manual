"""Bind the M20/M8 diffuse diagnostics into BKL-046's residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ANNUAL = "ZTF2018/ZTF2019"
NB_LABELS = ("NB659/ZTF2018", "NB659/ZTF2019")
CONFIG = "plane+r+i"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(report):
    return (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def summarize_blocks(panel):
    grids = [grid for group in panel["blocks"].values() for grid in group.values()
             if grid["status"] == "COMPUTED"]
    need(bool(grids) and all(grid["blocks"] >= 6 for grid in grids), "SPATIAL_BLOCK_COUNT")
    ranges = {}
    for key in (ANNUAL, *NB_LABELS):
        lows = [grid["bootstrap2_5"][key] for grid in grids]
        highs = [grid["bootstrap97_5"][key] for grid in grids]
        ranges[key] = dict(minLower=min(lows), maxUpper=max(highs),
                           gridsIncludingZero=sum(a <= 0 <= b for a,b in zip(lows,highs,strict=True)))
    return dict(eligibleGrids=len(grids), intervals=ranges)


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    inputs = {}
    for name,pin in pins.items():
        raw = (root / "fonti" / f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest()==pin["sha256"],"SOURCE:"+name)
        inputs[name] = json.loads(raw)
    knowledge, ledger = inputs["knowledge"], inputs["ledger"]
    need(knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V328"
         and ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V328"
         and ledger["knowledgeSha256"]==pins["knowledge"]["sha256"],"PARENT_V328")
    need(ledger["coverage"]==dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                                  scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and all(axis["open"] for axis in ledger["axes"])
         and len(ledger["axes"])==25 and not ledger["completeGithubTransferVerified"]
         and not ledger["finalKnowledgeAccepted"], "COVERAGE_OR_COMPLETION")
    m20, blocks = inputs["m20"], inputs["m20blocks"]
    baseline = m20["result"]
    need(m20["minimumShassaPixels"]==baseline["pixels"]==250
         and baseline["pixelsWithTwoPerYear"]==230 and baseline["samples"]==14690
         and len(baseline["visitIds"]["year2018"])==len(baseline["visitIds"]["year2019"])==11
         and blocks["inputReportSha256"]==pins["m20"]["sha256"]
         and blocks["replicatesPerOrigin"]==1024 and not blocks["resamplingRefitsModels"]
         and not m20["calibratedAbsoluteDiffuseFlux"]
         and all(report["nativeExecutions"]==report["scientificClosures"]==0 for report in (m20,blocks)),
         "M20_SCOPE")
    mr = baseline["results"]["MAGZP_relative_background"]["models"][CONFIG]["rank"]
    delta = {key:mr[key]["all"] for key in (ANNUAL,*NB_LABELS)}
    need(all(abs(value-blocks["result"]["baseline"][key])<=1e-14 for key,value in delta.items()),
         "M20_BLOCK_BINDING")
    m20_summary = dict(references=["m20","m20blocks"], samples=baseline["samples"],
                       cells=baseline["cells"], shassaPixels=baseline["pixels"], correlations=delta,
                       bootstrapConditionalOnResiduals=summarize_blocks(blocks["result"]))
    meta, vphas, initial, gaia, comparison = (
        inputs[key] for key in ("m8metadata","m8vphas","m8initial","m8gaia","m8diagnostic"))
    need(meta["separationFromM20ComparisonDeg"]>.99 and meta["ztfNights"]=={"2018":7,"2019":19}
         and not meta["releaseCalibrationOrFITSQualityEvaluated"] and not vphas["ztfQualityVerified"]
         and vphas["confidenceUsedAsQualityNotVariance"]
         and gaia["previousCoverage"]["sha256"]==pins["m8initial"]["sha256"],
         "M8_INPUT_SCOPE")
    need(gaia["previousCoverage"]["coverage"]==initial["coverage"]
         and gaia["previousCoverage"]["qualifiedNights"]==initial["qualifiedDistinctNights"]
         and gaia["gaiaCone"]["rows"]==10771
         and gaia["pins"]["BKL046-M8-Pesi-Pixel-20261207/campioni.npz"]==vphas["sampleArraySha256"]
         and comparison["pins"]["BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json"]==pins["m8gaia"]["sha256"]
         and comparison["pins"]["BKL046-M8-ZTF-Gaia-Copertura-20261207/flussi.npz"]==gaia["convolvedFluxSha256"]
         and not any((initial["scientificClosure"],gaia["scientificClosure"],
                      initial["nativePixInsightAdmissionRequested"],gaia["nativePixInsightAdmissionRequested"])),
         "M8_SOURCE_BINDING")
    qualification = comparison["qualification"]
    need(not qualification["m8Qualified"] and not qualification["vphasPsfHomogenizationApplied"]
         and not qualification["absoluteCalibration"]
         and qualification["nativeExecutions"]==qualification["scientificClosures"]==0
         and qualification["m20ReferenceMinShassaPixels"]==m20["minimumShassaPixels"],
         "M8_DIAGNOSTIC_BOUNDARY")
    panels = {}
    for field,levels in comparison["shassaFields"].items():
        panels[field] = {}
        for level,panel in levels.items():
            support = gaia["coverage"]["twoEpochs"][level]
            need(panel["pixels"]==support["shassaPixels"][field] < m20["minimumShassaPixels"]
                 and panel["cells"]<=support["cells"] and panel["samples"]<=support["samples"],
                 "M8_DIAGNOSTIC_SUPPORT")
            scores = panel["results"]["MAGZP_relative_background"]["models"][CONFIG]["rank"]
            block = summarize_blocks(panel["pairedSpatialBlocks"])
            need(block["intervals"][ANNUAL]["minLower"]>.978
                 and all(block["intervals"][k]["gridsIncludingZero"] for k in NB_LABELS),
                 "M8_CONDITIONAL_INTERPRETATION")
            panels[field][level] = dict(samples=panel["samples"], cells=panel["cells"],
                                       shassaPixels=panel["pixels"],
                                       correlations={key:scores[key]["all"] for key in (ANNUAL,*NB_LABELS)},
                                       bootstrapConditionalOnResiduals=block)
    m8_summary = dict(references=["m8metadata","m8vphas","m8initial","m8gaia","m8diagnostic"],
                       geometricNights=meta["ztfNights"], qualityLimitVphas=90,
                       selectedPsfTargetArcsec=gaia["targetFwhmArcsec"],
                       measuredSupport=gaia["coverage"]["twoEpochs"], diagnosticsByShassaField=panels,
                       m20ReferenceThresholdReached=False,
                       correlatedFieldsUseSameSky=True, noAbsoluteCalibration=True)
    evidence = dict(m20DiffuseInterepoch=m20_summary,m8CrossFieldDiagnostic=m8_summary)
    new_knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V329",baseVersion=knowledge["baseVersion"],
                                parentSha256=pins["knowledge"]["sha256"],delivery=knowledge["delivery"],
                                dependencies=knowledge["dependencies"],scientificClosures=0,
                                finalKnowledgeAccepted=False,additions=evidence))
    axis_links = {
        "FILTER_COLOR/1": (["m20","m8diagnostic"], "Mapping test of ZTF r, VPHAS+ NB659 and SHASSA on retained support."),
        "FILTER_COLOR/3": (["m8vphas","m8initial","m8gaia","m8diagnostic"], "Nominal ZTF PSF with DQ. VPHAS+ PSF homogenization remains open."),
        "FILTER_COLOR/4": (["m20","m20blocks","m8diagnostic"], "Held-quadrant background and continuum, conditional block sensitivity."),
    }
    axes = []
    matched = set()
    for previous in ledger["axes"]:
        axis = dict(previous)
        if axis["id"] in axis_links:
            need("additionalEvidenceV329" not in axis,"UNEXPECTED_EXISTING_EVIDENCE")
            refs,scope=axis_links[axis["id"]]
            axis["additionalEvidenceV329"]=dict(references=refs,scope=scope,statusChanged=False)
            matched.add(axis["id"])
        need({k:v for k,v in axis.items() if k!="additionalEvidenceV329"}==previous,"AXIS_STATE_CHANGED")
        axes.append(axis)
    need(matched==axis_links.keys(),"AXIS_BINDING")
    new_ledger = dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V329",axes=axes,
                      previousLedgerSha256=pins["ledger"]["sha256"],knowledgeSha256=sha256(new_knowledge).hexdigest(),
                      scientificClosuresAdded=0,reconciliationV329=dict(sources=pins,criteriaSupplemented=sorted(matched),
                      absoluteCalibrationAccepted=False,crossFieldConfirmationAccepted=False))
    output.mkdir()
    for name,raw in (("conoscenza-v329.json",new_knowledge),("rendiconto-v329.json",encode(new_ledger))):
        with (output/name).open("xb") as file:
            file.write(raw)
        print(name,sha256(raw).hexdigest())


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
