"""Measure the same MUSE photometry models on disjoint registered visits."""

import hashlib
import io
import json
from pathlib import Path
import sys
import warnings
import zipfile

PSF_PIN="5edfffec23f0b29a492626c8d3ec9cf07c9c76a9d241e8c57cc89f3e15093a99"
COMBINED_PIN="01c4af50bf7f3ca25a5b094df4d3e0c6e44cfbb0de36297828d5b1dd5e6a4b4a"
EPOCH_PIN="ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc"
CUT_PIN="f2e70e36cc92dc918c8f61c019bb69bb96510f769e0e65a8a96f3cf000acaf75"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def modules(root,work):
    model=dict(__name__="psf",np=np,fits=fits,WCS=WCS,least_squares=least_squares)
    exec(compile(checked(work/"estrai-psf.py",PSF_PIN),"v685/estrai-psf.py","exec"),model)
    base=dict(__name__="aperture",np=np)
    source=root/"BKL046-SPCC-NGC1850-MUSE-rapporti-v684/confronta.py"
    exec(compile(checked(source,model["BASE_PIN"]),"v684/confronta.py","exec"),base)
    return model,base


def passbands(root,base):
    xp=json.loads(base["pinned"](root/"BKL046-SPCC-NGC1850-XP-v668/riscontro.json","xp"))
    throughput=base["pinned"](root/"BKL046-SPCC-WFC3-narrowband-v663/UVIS-stsci.zip","throughputs")
    output={}
    with zipfile.ZipFile(io.BytesIO(throughput)) as archive:
        for name in base["BANDS"]:
            raw=archive.read(f"wfc3_uvis2_{name.lower()}.txt")
            if hashlib.sha256(raw).hexdigest()!=xp["filterSha256"][name]:
                raise ValueError(f"Throughput hash mismatch: {name}")
            output[name]=np.loadtxt(io.BytesIO(raw)).T
    return output


def measure(cuts,visits,model,base,bands,work):
    output={}
    for cut in cuts:
        sid=cut["sourceId"]
        visit=visits[cut["product"]]
        diagnostic,=[x for x in visit["diagnostic"]["targetDiagnostic"] if x["sourceId"]==sid]
        if not visit["registrationQualified"] or not diagnostic["coveredAndMatched"]:
            raise ValueError("Astrometry invalid")
        path=work/cut["name"]
        if path.stat().st_size!=cut["bytes"]:
            raise ValueError(f"Unexpected size: {path.name}")
        def pinned_input(path_arg,key):
            if key!=sid or path_arg!=path:
                raise ValueError("Unexpected source")
            return checked(path_arg,cut["sha256"])
        pinned={**base,"pinned":pinned_input}
        models=model["extract"](pinned,path,sid,diagnostic["cutoutCenterWorld"],bands)
        output.setdefault(cut["product"],{})[sid]=models
    return output


def colour(trials,band):
    return {name:r["ratios"][band] for name,r in trials.items() if r["eligible"]}


def main(root):
    model_root=root/"BKL046-SPCC-NGC1850-MUSE-PSF-v685"
    work=root/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
    model,base=modules(root,model_root)
    bands=passbands(root,base)
    combined=json.loads(checked(model_root/"riscontro.json",COMBINED_PIN))
    visit_data=json.loads(checked(work/"riscontro.json",EPOCH_PIN))
    cuts=json.loads(checked(work/"ritagli.json",CUT_PIN))
    visits={v["product"]:v for v in visit_data["products"]}
    results=measure(cuts,visits,model,base,bands,work)
    b,a=base["B"],base["A"]
    pair,=[pid for pid,stars in results.items() if set(stars)=={a,b}]
    hst_path=root/"BKL046-SPCC-NGC1850-MUSE-rapporti-v684/riscontro.json"
    hst=json.loads(checked(hst_path,model["REPORT_PIN"]))["comparisons"]
    comparison={}
    for band in ("F502N","F673N"):
        a_single,b_single=[colour(results[pair][sid],band) for sid in (a,b)]
        ratios={k:b_single[k]/a_single[k] for k in a_single.keys() & b_single.keys()}
        ratios=dict(sorted(ratios.items()))
        res=[h/m-1 for h in hst[band]["hst"].values() for m in ratios.values()]
        combined_ratios=combined["comparison"][band]["psf"]
        shift={k:ratios[k]/combined_ratios[k]-1 for k in ratios if k in combined_ratios}
        epochs={}
        for pid,stars in results.items():
            b_colour=colour(stars[b],band)
            changes={k:v/b_single[k]-1 for k,v in b_colour.items() if k in b_single}
            epochs[pid]=dict(colours=b_colour,relativeToPairEpochByModel=changes)
        comparison[band]=dict(pairByModel=ratios,
                              hstOverPairMinusOne=[min(res),max(res)] if res else None,
                              pairOverCombinedMinusOne=shift, fainterStarVisits=epochs)
    print(json.dumps(dict(schema="BKL046-MUSE-photometric-visits-v687",pairVisit=pair,
                          observationWindowsMjd={p:visits[p]["mjd"] for p in results},
                          comparison=comparison,models=results,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
