"""Consolidate ZTF science evidence into the open BKL-046 baseline."""
import hashlib
import json
from pathlib import Path
import sys

INDEX = "9ffcc77da6edb62b459b932de10c0a0de99d546a6c080d2ff45b503a8ac22e63"
COVERAGE = {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
            "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path, pin):
    raw = path.read_bytes()
    require(sha(raw) == pin, f"Source differs: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def endpoints(values):
    require(len(values)>0,"Empty evidence interval")
    return [min(values),max(values)]


def main(folder, output):
    sources = read(folder/"fonti.json",INDEX)
    evidence = {name:read(folder/name,meta["sha256"]) for name,meta in sources.items()}
    ledger,parent=evidence.pop("rendiconto-v277.json"),evidence.pop("conoscenza-v277.json")
    require(ledger["coverage"]==COVERAGE and len(ledger["axes"])==25
            and all(row["open"] for row in ledger["axes"])
            and len({row["id"].partition("/")[0] for row in ledger["axes"]})==7
            and len(ledger["ownerCriteria"])==19
            and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            and ledger["knowledgeSha256"]==sources["conoscenza-v277.json"]["sha256"]
            and not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"],
            "Unexpected parent scope")
    require(all(row["scientificClosures"]==0 and row["nativeExecutions"]==0 for row in evidence.values()),
            "Evidence promoted beyond offline scope")
    synthetic,levels=evidence["iniezioni.json"],evidence["notti.json"]
    require(synthetic["observedCellsAndDq"] and synthetic["injectedPairedDeltaAndNoise"]
            and not levels["measuredDetectorGain"] and not levels["independentIlluminationCalibration"],
            "Calibration evidence has unexpected scope")
    synthetic_table={}
    for field in ("Orion","M20"):
        rows=synthetic["fields"][field]["scenarios"]
        stable=[row for row in rows if row["doses"]==[1,1]]
        different=[row for row in rows if row["doses"]==[.95,1.05]]
        require(len(stable)==len(different)==1,"Missing equal-count comparison")
        synthetic_table[field]={"gainRmseDnEqualLevels":stable[0]["cases"]["mixed"]["medianCoefficientRmseDn"][1],
                                "gainRmseDnDifferentLevels":different[0]["cases"]["mixed"]["medianCoefficientRmseDn"][1]}
    conditions=levels["fields"]
    require(conditions["Orion"]["allSectorsQualified"] and not conditions["M20"]["allSectorsQualified"]
            and conditions["M20"]["qualifiedSectorCount"]==7, "Spatial coverage differs")

    flats,bias,joint=evidence["otto-flat.json"],evidence["bias.json"],evidence["congiunti.json"]
    require(flats["observedCount"]==8 and len(flats["comparisons"])==28
            and not flats["absoluteGainMeasured"] and bias["originalBiasCount"]==8
            and len(bias["fullDetectorComparisons"])==28 and bias["excludesStarflatAndLinearity"]
            and joint["linearizedHighFrequencyStageOnly"], "Calibration comparison scope differs")
    m20=joint["fields"]["M20"]
    bright_pairs=[row for row in m20["pairwiseContrasts"] if row["first"]=="20180622292558"]
    require(len(bright_pairs)==2 and all(row["selectedCellCount"]==60 for row in bright_pairs),
            "Common M20 support differs")

    sky,noise32,noise16,logs=(evidence[name] for name in ("controlli.json","rumore32.json","rumore16.json","log-pipeline.json"))
    require(not sky["causalAttributionEstablished"] and not noise16["independentCausalAttribution"]
            and not logs["uncertaintyMapsCompared"] and not logs["rawPixelsReprocessed"]
            and len(logs["logStatistics"])==4 and all(len(row)==4 for row in logs["logStatistics"].values()),
            "Whole-quadrant evidence scope differs")
    july=lambda date: date.startswith("201807")
    sky_medians=[row["brightMinusOtherMedianPairedDn"]
                 for ccd,series in sky["results"].items() if ccd!="8"
                 for date,row in series["test"]["comparisons"].items() if july(date) and row["qualified"]]
    measured,expected=[],[]
    for ccd,series in noise16["ccds"].items():
        require(len([row for date,row in series.items() if july(date) and row["qualified"]])==2,
                f"July noise coverage differs: {ccd}")
        for date,row in series.items():
            if july(date):
                expected.append(row["medianHeaderVarianceRatio"])
                measured.extend(row["estimates"][axis]["medianObservedVarianceRatio"]
                                for axis in ("horizontalLag1","verticalLag1"))
    require(not any(row["qualified"] for ccd in ("8","14") for row in noise32["ccds"][ccd].values()),
            "The 32-pixel support failure was not retained")
    linearity=[abs(row["changeFromLinearityFormulaDn"]) for series in logs["comparisons"].values() for row in series.values()]
    require(len(sky_medians)==6 and len(measured)==16 and len(linearity)==12,"Scientific denominator differs")

    findings={
        "ztfSeparationByIllumination":{"sources":[sources["iniezioni.json"],sources["notti.json"]],
            "conditionalGainErrors":synthetic_table,"m20CommonSectors":conditions["M20"]["qualifiedSectorCount"],
            "m20ConditionWithoutJune22":conditions["M20"]["eachNightOmitted"]["20180622292558"]["condition"],
            "boundary":"Le iniezioni usano perturbazioni e rumore imposti. Le esposizioni misurano il livello di cielo senza calibrazione indipendente della dose."},
        "ztfBiasAndFlat":{"sources":[sources["otto-flat.json"],sources["bias.json"],sources["congiunti.json"]],
            "calibrationsPerKind":8,"pairsPerKind":28,
            "m20June22ObservedDifferenceAbsDn":endpoints([abs(row["originalMedianPairedDn"]) for row in bright_pairs]),
            "m20June22LargestJointSubstitutionDn":max(row["maxAbsoluteChangeOfMedianDn"] for row in bright_pairs),
            "boundary":"Sostituzione dello stadio ad alta frequenza in approssimazione lineare. La pipeline non è stata rieseguita."},
        "ztfSimultaneousSkyAndNoise":{"sources":[sources["controlli.json"],sources["rumore32.json"],sources["rumore16.json"],sources["log-pipeline.json"]],
            "simultaneousControlJulySkyIncreaseDn":endpoints(sky_medians),
            "matchedJulyLag1VarianceRatio":endpoints(measured),"headerApproximationVarianceRatio":endpoints(expected),
            "maximumLinearityFormulaEffectDn":max(linearity),
            "boundary":"La variazione è contemporanea su più CCD. Le misure usano le stesse esposizioni e la causa fisica resta aperta."},
    }
    axes={"DIFFUSE_BACKGROUND/2":["ztfSeparationByIllumination","ztfBiasAndFlat","ztfSimultaneousSkyAndNoise"],
          "NOISE_FLUX/1":["ztfSimultaneousSkyAndNoise"]}
    owners={"OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":list(findings),
            "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":list(findings),
            "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":list(findings)}
    for rows,mapping in ((ledger["axes"],axes),(ledger["ownerCriteria"],owners)):
        require(mapping.keys()<={row["id"] for row in rows},"Missing expected criteria")
        for row in rows:
            if row["id"] in mapping:
                row["additionalEvidenceV278"]={"references":mapping[row["id"]],"statusChanged":False}
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V278",baseVersion=parent["baseVersion"],
                   parentSha256=sources["conoscenza-v277.json"]["sha256"],delivery=parent["delivery"],
                   additions=findings,finalKnowledgeAccepted=False,scientificClosures=0)
    body=encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V278",previousLedgerSha256=sources["rendiconto-v277.json"]["sha256"],
                  knowledgeSha256=sha(body),scientificClosuresAdded=0,
                  reconciliationV278=dict(sourceIndexSha256=INDEX,sources=sources,findings=findings,
                                           axesSupplemented=sorted(axes),ownerCriteriaSupplemented=sorted(owners)))
    output.mkdir()
    with (output/"conoscenza-v278.json").open("xb") as writer:
        writer.write(body)
    with (output/"rendiconto-v278.json").open("xb") as writer:
        writer.write(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
