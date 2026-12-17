"""Preserve BKL-046's residual ledger while adding verified sky and detector limits."""
from copy import deepcopy
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == expected, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in ledger["axes"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V297"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V297"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage
            and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    for key, report in documents.items():
        if key in ("ledger","knowledge"):
            continue
        execution = "nativePixInsightExecutions" if key in ("wfpc","wfpcSupport") else "nativeExecutions"
        require(report[execution]==report["scientificClosures"]==0,"NATIVE_SCOPE:"+key)
    leo = documents["leo"]
    cohorts = leo["byCohort"]
    require(leo["rawPhotometryReplayByteExact"] and leo["disjointStellarIdentitiesFromM51"]
            and leo["sameNightNominalOptics"] and leo["offsetsAndConstantReferenceInvarianceVerified"]
            and {key:row["stars"] for key,row in cohorts.items()}==dict(allMeasured=50,other=31,priorXp=19),
            "LEO_COHORT")
    gap = {}
    for group in ("allMeasured","other"):
        rows = cohorts[group]["pairs"]
        require(set(rows)=={"1-2","1-3","2-3"},"LEO_PAIRS")
        gap[group] = {pair:row["bilinearMinusDirectMag"] for pair,row in rows.items()}
        for row in rows.values():
            require(max(row["bilinearMinusDirectMag"]) < 0
                    and row["starDeletion"]["bilinearLowerCounts"] == [cohorts[group]["stars"]]*2
                    and all(max(region["gap"])<0 for region in row["quadrantDeletion"].values()),
                    "LEO_OMISSION")
    xp = cohorts["priorXp"]["pairs"]["1-2"]["bilinearMinusDirectMag"]
    require(xp[0]>0>xp[1],"LEO_XP_EXCEPTION")
    fields = documents["nights"]["fields"]
    require({k:v["localExifDates"] for k,v in fields.items()}==
            {"Leo":{"2022-03-11":105},"M51":{"2022-03-11":159}}
            and all(v["exactFullRawControls"]==3 for v in fields.values()),"NIGHT_SCOPE")
    bkg = documents["background"]
    require(bkg["entirePreviousCommonSupportReportReplayed"]
            and bkg["affinePlaneInjectionInvarianceVerified"] and not bkg["psfMatchingPerformed"]
            and len(bkg["matchedCases"])==22,"BACKGROUND_SCOPE")
    for case in bkg["matchedCases"]:
        full,removed = (case["cases"][name] for name in ("none","negativeXPositiveY"))
        for model in ("constantMedian","affineOLS"):
            old,new = full["methods"][model],removed["methods"][model]
            require(old["previousHstPositiveDecamNegative"]
                    and new["contrasts"]["LMC_c45_T09"]>0>new["contrasts"]["LMC_c47_T08"],
                    "BACKGROUND_TILE_SIGN")
    wfpc, support, widths = (documents[k] for k in ("wfpc","wfpcSupport","widths"))
    require(wfpc["entirePreviousCoverageReportReplayed"] and support["entirePreviousCommonSupportReportReplayed"]
            and widths["entirePreviousCommonSupportReportReplayed"] and not wfpc["fullPsfQualified"]
            and not support["psfMatchingQualified"] and not widths["psfMatchingQualified"]
            and len(widths["discoveryCoreStates"])==4 and len(widths["rows"])==1152,"WIDTH_SCOPE")
    local = support["localCoreWidthsArcsec"]
    require(len(local)==2 and len(support["rows"])==96 and wfpc["matched"]["1"]["GaiaProperMotion"]["stars"]==3
            and all(summary["1"]["modes"]["GaiaProperMotion"]["localWidthsArcsec"]==local[key]
                    for key,summary in wfpc["byVisitChip"].items()),"WFPC2_CORES")
    filtered = [row for row in support["rows"] if row["scenario"]!="unsmoothed"]
    require(len(filtered)==64 and all(row["previous"]==row["measuredWidth"]
                                      and not row["measuredWidthAccepted"] for row in filtered),
            "WFPC2_FILTERED_SUPPORT")
    geometry = documents["geometry"]
    require(len(geometry["candidates"])==150 and sum(r[4] for r in geometry["candidates"])==83
            and len(geometry["cases"])==1992 and not geometry["psfMatchingQualified"]
            and geometry["entirePreviousCommonSupportReportReplayed"],"GEOMETRY_SCOPE")
    accepted = Counter((row[0], row[1]) for row in geometry["cases"] if row[5]>=.5)
    require(accepted=={("WFC3DeMCELS",3):38,("WFC3DeMCELS",5):54}
            and set(geometry["selected"])=={"WFC3DeMCELS/3","WFC3DeMCELS/5"},"GEOMETRY_SELECTION")
    maxima = {}
    for key,row in geometry["selected"].items():
        candidate = geometry["candidates"][row["candidate"]]
        require(candidate[-2]>=16 and row["worstSupport"]==geometry["maxWorstSupport"][key],"GEOMETRY_FROZEN_APERTURE")
        maxima[key] = dict(separationArcsec=candidate[-2],worstSupport=row["worstSupport"])
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V298",baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2],delivery=parent["delivery"],
        finalKnowledgeAccepted=False,scientificClosures=0,
        additions=dict(
            sameNightEos6d=dict(leoPairedGapsMag=gap,leoXpSubsetPair12GapsMag=xp,
                exifDate="2022-03-11",verifiedRawExposureDates=264,replicationAcrossNights=False),
            diffuseBackground=dict(caseCount=22,shareCenter=True,tileSignAfterOmittingOneQuadrantChanged=True,
                bothConstantAndAffineTested=True),
            angularCoverage=dict(wfpc2LocalWidthsArcsec=local,filteredCasesWithCoverageUnchanged=64,
                threeInstrumentPassesAtPriorCenter=0,selectedWfc3DeMCELSApertures=maxima,
                bestCoverageByScopeAndRadius=geometry["maxWorstSupport"],actualFinalDeMCELSPSFMeasured=False))))
    revisions = {
        "CFA_DITHER_DRIZZLE/4": (["leo","nights"],"Require a different night for the nominally matched camera/telescope, and retain separate direct-versus-debayer precision and external reference endpoints."),
        "FILTER_COLOR/4": (["leo","nights"],"Use a frozen same-configuration cohort on a new night and retain the prior-XP subset sensitivity as a specific selection check."),
        "DIFFUSE_BACKGROUND/1": (["geometry"],"Use the two newly qualified coverage apertures as real-image controls and retain explicit morphology and uncertainty requirements for native scientific closure."),
        "DIFFUSE_BACKGROUND/2": (["background"],"Confirm both additive and sensitivity controls on real paired data. A sign change under an annulus omission does not identify multiplicative sensitivity."),
        "DIFFUSE_BACKGROUND/3": (["background","geometry"],"Freeze the aperture and annulus configuration together, retain rejected support regions and verify on other independently acquired fields."),
        "PSF_PIXEL/3": (["widths","wfpc","wfpcSupport","geometry"],"Obtain effective line-emission PSF evidence for the final continuum-subtracted tiles and repeat with measured PSFs and sufficient support."),
    }
    for key,(refs,next_check) in revisions.items():
        require("additionalEvidenceV298" not in axes[key],"IMMUTABLE_LINK")
        axes[key]["additionalEvidenceV298"] = dict(references=refs,statusChanged=False,nextCheck=next_check)
    keys = ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V298",previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
                  reconciliationV298=dict(sources=sources,criteriaSupplemented=sorted(revisions)))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        row.pop("additionalEvidenceV298",None)
    del reverse["reconciliationV298"]
    for key in keys:
        reverse[key]=previous[key]
    require(reverse==previous,"UNSCOPED_CHANGE")
    destination.mkdir()
    for name,value in (("conoscenza-v298.json",knowledge),("rendiconto-v298.json",encode(ledger))):
        with (destination/name).open("xb") as stream:
            stream.write(value)
        print(name,digest(value))


if __name__=="__main__":
    consolidate(Path(sys.argv[1]),Path(sys.argv[2]))