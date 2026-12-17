"""Preserve BKL-046 and reconcile the M8 Gaia continuum profile and astrometry controls."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from collections import Counter
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={}
    for pin in pins:
        name=pin["name"]
        assert name not in raw and pin["file"]==name+".json"
        data=(root/"fonti"/pin["file"]).read_bytes()
        assert (len(data),digest(data),sha1(f"blob {len(data)}\0".encode()+data).hexdigest())==(
            pin["bytes"],pin["sha256"],pin["gitBlob"]),name
        raw[name]=data
    assert raw.keys()=={"knowledge","ledger","profile","translation"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V355"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V355" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    from statistics import median

    assert profile["schema"]=="BKL046_M8_MUSE_STELLAR_SCALE_DIFFUSE_SENSITIVITY_V1"
    assert translation["schema"]=="BKL046_M8_MUSE_PRERESAMPLE_BLUR_V1"
    assert profile["product"]==translation["product"]
    assert not profile["diffusePsfVerified"] and not translation["relativePsfMeasured"]
    assert not any(result[key] for result in (profile,translation) for key in ("scientificClosures","nativeExecutions"))
    assert len(profile["comparisons"])==len(translation["comparisons"])==16
    assert 0.39<translation["nativeKernel"]["realizedSigmaArcsec"]<0.4
    assert profile["realizedDiscreteSigmaArcsec"]==translation["postMappingKernelSigmaArcsec"]
    pairs=[]
    for before,after in zip(profile["comparisons"],translation["comparisons"],strict=True):
        assert before["status"]==after["status"]
        for key in ("training","held","phaseArcsec","left","right"):
            assert before[key]==after[key]
        if after["status"]=="EVALUATED":
            assert after["sharedNativePixels"]==0 and after["nativeTrainPixels"]>0 and after["nativeHeldPixels"]>0
            studied=after["heldMetrics"]["NB659Lines"]
            assert studied["postMappingRmsRatio"]==before["fixed"]["held"]["NB659Lines"]["rmsRatioToIdentity"]
            pairs.append((studied["preMappingRmsRatio"],studied["postMappingRmsRatio"]))
    assert len(pairs)==4
    pre,post=zip(*pairs,strict=True)
    evidence=dict(M8DiffuseResamplingSensitivity=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"], product=profile["product"],
                    simultaneousHeldSplits=4, insufficientSupportSplits=12,nativePixelScaleArcsec=translation["nativeKernel"]["pixelScaleArcsec"],
                    nativeGaussianSigmaArcsec=translation["nativeKernel"]["realizedSigmaArcsec"],
                    postMappingGaussianSigmaArcsec=translation["postMappingKernelSigmaArcsec"],
                    medianRmsRatioBeforeMapping=median(pre),medianRmsRatioAfterMapping=median(post),
                    sameEffectiveKernelAcrossOrders=False,relativeDiffusePsfVerified=False,
                    scientificClosures=0,nativeExecutions=0),
                    outstanding=["Separate WCS order from the effective width using matched perturbations and independent exposures",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V356",baseVersion=355,
                          parentSha256=digest(raw["knowledge"]),incrementV356=evidence,sourcePinsV356=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V356",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV356=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v356.json").write_bytes(data)
    (output/"rendiconto-v356.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))