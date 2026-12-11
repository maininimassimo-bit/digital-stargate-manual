"""Bind resolved M8 line response and photometric controls to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    inputs={}
    for name,pin in pins.items():
        raw=(root/"fonti"/f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest()==pin["sha256"],"SOURCE:"+name)
        inputs[name]=json.loads(raw)
    knowledge,ledger=inputs["knowledge"],inputs["ledger"]
    need(knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V330"
         and ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V330"
         and ledger["knowledgeSha256"]==pins["knowledge"]["sha256"]
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],"PARENT_V330")
    need(ledger["coverage"]==dict(criteria=14521,requirements=4920,ownerCriteriaOpen=19,
                                  scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
         and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and len(ledger["ownerCriteria"])==19 and len(ledger["axes"])==25
         and all(a["open"] for a in ledger["axes"]),"COVERAGE")
    names=("spectra","doublet","held","blocks","zero","points","xp","casu","injection")
    spec,doublet,held,blocks,zero,point,xp,casu,injection=(inputs[n] for n in names)
    need(all(inputs[n]["scientificClosures"]==inputs[n]["nativeExecutions"]==0 for n in names),"EVIDENCE_SCOPE")
    need(spec["segment"]=="B" and spec["spaxelsEachBinSide"]==20
         and not spec["localMeasuredExposureThroughput"] and not spec["absoluteDiffuseCalibration"]
         and doublet["sourceSha256"]==pins["spectra"]["sha256"] and doublet["selectionIsSensitivityOnly"],
         "SPECTRAL_BINDING")
    need(held["inputReportSha256"]==pins["spectra"]["sha256"] and held["previousSpectraReplayed"]
         and held["sameSpectralAndPhotometricSupport"] and not held["exactPsfMatchQualified"]
         and blocks["sourceSha256"]==pins["held"]["sha256"] and not blocks["resamplingRefitsModels"]
         and not held["absoluteDiffuseCalibrationAccepted"],"HELD_BINDING")
    need(zero["pins"]["BKL046-M8-MUSE-VPHAS-Raccordo-20261208/riscontro.json"]==pins["held"]["sha256"]
         and not zero["exactPsfMatchQualified"] and not zero["absoluteDiffuseCalibrationAccepted"]
         and point["pins"]["BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json"]==pins["zero"]["sha256"]
         and xp["pins"]["BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json"]==pins["zero"]["sha256"]
         and casu["pins"]["BKL046-M8-VPHAS-GaiaXP-20261208/riscontro.json"]==pins["xp"]["sha256"]
         and injection["pins"]["BKL046-M8-VPHAS-CASU-Aperture-20261208/riscontro.json"]==pins["casu"]["sha256"],
         "CROSS_CALIBRATION_CHAIN")
    need(0==point["uniqueStableSources"] and xp["usesAbsoluteXpBaseline"] and xp["exactRosterRecovered"]
         and not xp["xPFluxCovariancePropagated"] and not xp["absoluteDiffuseCalibrationAccepted"]
         and not casu["absoluteDiffuseCalibrationAccepted"] and not injection["absoluteDiffuseCalibrationAccepted"]
         and injection["empiricalBackgroundFromUnchangedFrame"] and not injection["profileMatchedToRealStars"],
         "STELLAR_AND_INJECTION_SCOPE")
    need(point["vphasObservationDate"]==xp["vphasObservationDate"]==injection["scienceDate"]
         =="2012-06-11T06:57:47.485","OBSERVATION_TIME")
    fields={}
    for cube in spec["cubes"]:
        name=cube["cube"]
        need(all(b["vphasExtension"]==23 and b["vphasDetector"]=="ESO_CCD_#79" for b in cube["bins"]),
             "CCD_AND_SEGMENT_B")
        a=held["folds"][name]
        b=blocks["byCube"][name]
        z=zero["heldComparisons"][name]
        need(a["heldBins"]==b["heldBins"]==z["heldBins"]<=cube["acceptedBins"],"PAIR_SELECTION")
        grids=[g for variants in b["grids"].values() for g in variants.values() if g["status"]=="COMPUTED"]
        need(len(grids)==12,"BLOCK_GRID")
        f=z["models"]["0.0/affine/0.0"]
        fields[name]=dict(spectralBins=cube["acceptedBins"],matchedPhotometryBins=a["heldBins"],
                 observedNiiContributionQ05Q50Q95=cube["observedNiiContributionNbP05P50P95"],
                 continuumMatchedLineRemovedQ05Q50Q95=cube["continuumMatchedLineRemovedP05P50P95"],
                 doubletAndHalphaScreen=doublet["byCube"][name]["doublet2_7To3_4HighHa"],
                 heldTripletMinusHalpha=dict(spearman=b["baseline"][0],rmsAdu=b["baseline"][1],
                      gridsPositiveRank=sum(g["q025Q50Q975"][0][0]>0 for g in grids),
                      gridsLowerRms=sum(g["q025Q50Q975"][2][1]<0 for g in grids),
                      gridsHigherRms=sum(g["q025Q50Q975"][0][1]>0 for g in grids),grids=len(grids)),
                 referenceZeroPoint=dict(fittedRelativeScale=f["empiricalScale"],fixedRmsAdu=f["rmsFixedAdu"],
                     freeRmsAdu=f["rmsFreeAdu"],localContrastScale=z["localContrastScaleP05P50P95"]))
    need(sum(c["spectralBins"] for c in fields.values())==403
         and sum(c["matchedPhotometryBins"] for c in fields.values())==396
         and all(c["heldTripletMinusHalpha"]["spearman"]>0 for c in fields.values()),"SAMPLE_COUNTS")
    published=casu["publishedCasuCatalogue"]
    xp_ratio=xp["tablesQ05Q50Q95ByShiftAndAperture"]["0.0"][2]
    all_injections=[values["prior"]["outerRecoveredFraction"][1]
                    for by_flux in injection["panels"].values() for values in by_flux.values()]
    need(sum(x["attempted"] for x in point["byCube"].values())==10
         and xp["sourceCount"]==casu["originalAperturesReproduced"]==23
         and published["clean"]==21 and casu["pairedAnnuli"]["sources"]==8
         and injection["injectedSites"]==60,"STELLAR_ROSTER")
    evidence=dict(m8ResolvedEmissionAndTransfer=dict(references=["spectra","doublet","held","blocks","zero"],
                   filterSegment="B",vphasCcd=79,byCube=fields,absoluteDiffuseCalibrationAccepted=False),
                  m8StellarScaleAndBackground=dict(references=["points","xp","casu","injection"],
                   vphasObservationDate=point["vphasObservationDate"],stableMusePointSources=0,
                   gaiaXpStars=xp["sourceCount"],gaiaXpRatioAt4ArcsecQ05Q50Q95=xp_ratio,
                   casuCleanMatches=published["clean"],casuCorrectedMedians=[r[1] for r in published["correctedRatiosHeader"]],
                   sameStarsAcrossSkyAnnuli=casu["pairedAnnuli"],injectedSites=injection["injectedSites"],
                   medianInjected4ArcsecRecoveryRange=[min(all_injections),max(all_injections)],
                   causeOfStellarScaleDiscrepancyEstablished=False))
    knowledge_raw=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V331",baseVersion=knowledge["baseVersion"],
                              parentSha256=pins["knowledge"]["sha256"],delivery=knowledge["delivery"],
                              dependencies=knowledge["dependencies"],scientificClosures=0,
                              finalKnowledgeAccepted=False,additions=evidence))
    links={
        "FILTER_COLOR/1":["spectra","doublet","held","blocks"],
        "FILTER_COLOR/2":["spectra","zero","xp"],
        "FILTER_COLOR/4":["held","blocks","zero","points","casu","injection"],
        "PSF_PIXEL/4":["points","casu","injection"],
    }
    axes=[]
    matched=set()
    for previous in ledger["axes"]:
        axis=dict(previous)
        key=axis["id"]
        if key in links:
            need("additionalEvidenceV331" not in axis,"EXISTING_EVIDENCE")
            axis["additionalEvidenceV331"]=dict(references=links[key],statusChanged=False)
            matched.add(key)
        need({k:v for k,v in axis.items() if k!="additionalEvidenceV331"}==previous,"AXIS_STATE_CHANGED")
        axes.append(axis)
    need(matched==links.keys(),"AXIS_BINDING")
    updated=dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V331",axes=axes,
                 previousLedgerSha256=pins["ledger"]["sha256"],knowledgeSha256=sha256(knowledge_raw).hexdigest(),
                 scientificClosuresAdded=0,reconciliationV331=dict(sources=pins,criteriaSupplemented=sorted(matched),
                 measuredExposureThroughputAccepted=False,absoluteDiffuseCalibrationAccepted=False))
    output.mkdir()
    for name,raw in (("conoscenza-v331.json",knowledge_raw),("rendiconto-v331.json",encode(updated))):
        with (output/name).open("xb") as file:
            file.write(raw)
        print(name,sha256(raw).hexdigest())


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
