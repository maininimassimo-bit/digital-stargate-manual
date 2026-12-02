"""Compare the target's visit-to-visit colours against a frozen ensemble."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

SELECTION="7ad7c3aa2587f9ab6ac4a2fe071d3f9919726d62086320259bb5204275674c8c"
MEASURE="0232187b6f652fa19c73e88caa0cb469304a988f1333a3d24fb3592aba3a6914"
TARGET_REPORT="52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def extract(work,selection,cuts,psf,base,bands):
    products={}
    for epoch_index,epoch in enumerate(selection["epochs"]):
        product=epoch["product"]
        entries={}
        if product in products:
            raise ValueError("Repeated visit")
        for star in epoch["centers"]:
            sid=star["sourceId"]
            cut=cuts.pop((product,sid))
            name=f"controllo-{epoch_index}-{sid}.fits"
            center=" ".join(f"{p:.10f}" for p in star["center"])
            if cut["name"]!=name or cut["circle"]!=f"{center} 0.0008333333333333":
                raise ValueError(f"Cutout metadata mismatch: {name}")
            path=work/name
            if path.stat().st_size!=cut["bytes"]:
                raise ValueError(f"Size mismatch: {name}")
            def pinned(path_arg,key):
                if path_arg!=path or key!=sid:
                    raise ValueError("Unexpected control input")
                return checked(path_arg,cut["sha256"])
            entries[sid]=psf["extract"]({**base,"pinned":pinned},path,sid,star["center"],bands)
        products[product]=entries
    if cuts:
        raise ValueError("Unrecognized cutouts")
    return products


def contrast(products,target,band):
    other={}
    reference=target["pairVisit"]
    for product,stars in products.items():
        if product==reference:
            continue
        deltas=target["comparison"][band]["fainterStarVisits"][product]["relativeToPairEpochByModel"]
        per_model={}
        for model,raw in deltas.items():
            controls={}
            for sid,trial in stars.items():
                a,b=(trial[model],products[reference][sid][model])
                if a["eligible"] and b["eligible"]:
                    controls[sid]=a["ratios"][band]/b["ratios"][band]
            if len(controls)<3:
                per_model[model]=dict(eligible=False,controlRatios=controls)
                continue
            values=list(controls.values())
            median=float(np.median(values))
            adjusted=(1+raw)/median-1
            leave_one_out=[(1+raw)/float(np.median(values[:i]+values[i+1:]))-1 for i in range(len(values))]
            per_model[model]=dict(eligible=True,rawTargetChange=raw,controlRatios=controls,
                                  controlMedianRatio=median,adjustedTargetChange=adjusted,
                                  leaveOneOutRange=[min(leave_one_out),max(leave_one_out)])
        kept=[m for m in per_model.values() if m["eligible"]]
        other[product]=dict(models=per_model,eligibleModels=len(kept),
                            adjustedRange=[min(v["adjustedTargetChange"] for v in kept),
                                           max(v["adjustedTargetChange"] for v in kept)] if kept else None)
    return other


def main(root,work):
    selection=json.loads(checked(work/"controlli.json",SELECTION))
    cut_list=[]
    manifest_hashes={}
    for epoch_index in range(len(selection["epochs"])):
        path=work/f"ritagli-{epoch_index}.json"
        raw=path.read_bytes()
        manifest_hashes[path.name]=hashlib.sha256(raw).hexdigest()
        cut_list.extend(json.loads(raw))
    cuts={(entry["product"],entry["sourceId"]):entry for entry in cut_list}
    if len(cuts)!=len(cut_list):
        raise ValueError("Duplicate manifest entries")
    parent=root/"BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
    target=json.loads(checked(parent/"riscontro.json",TARGET_REPORT))
    ns=dict(__name__="visits",np=np,fits=fits,WCS=WCS,least_squares=least_squares)
    exec(compile(checked(parent/"misura.py",MEASURE),"v687/misura.py","exec"),ns)
    psf,base=ns["modules"](root,root/"BKL046-SPCC-NGC1850-MUSE-PSF-v685")
    bands=ns["passbands"](root,base)
    products=extract(work,selection,cuts,psf,base,bands)
    comparisons={b:contrast(products,target,b) for b in ("F502N","F673N")}
    print(json.dumps(dict(schema="BKL046-MUSE-photometric-controls-v688",
                          manifestsSha256=manifest_hashes,
                          reference=target["pairVisit"],controls=selection["selected"],
                          stars=products,comparisons=comparisons,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
