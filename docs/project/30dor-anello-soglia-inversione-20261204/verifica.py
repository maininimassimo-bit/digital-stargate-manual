"""Determine the sharp bounded-rim perturbation needed to cross zero contrast."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
PREVIOUS=HERE.parent/"BKL046-30Dor-anello-mediana-limiti-20261203"
PIN="bad4b1293f25945fc2b0a083ccbe434537bedb71113aae0de4ad28ca0b4d8d8e"
REPORT="f9021ad865f431891856de85013115a5e8eefdc7dcda38f60ab6fbbbe23ff775"

def median_insert(z,n,value,np):
    left=int(np.searchsorted(z,value,side="left"))
    count=len(z)+n
    def select(index):
        if index<left:
            return z[index]
        if index<left+n:
            return value
        return z[index-n]
    return float((select((count-1)//2)+select(count//2))/2)

def sensitivity(z,mean,seen,unknown,np):
    count=len(unknown)
    center=float(np.median(z))
    mad=float(np.median(np.abs(z-center)))
    if not np.isfinite(mad) or mad<=0 or not count:
        raise ValueError("Invalid bounded-rim baseline")
    signs=1 if seen>0 else -1
    def hazard(k):
        return signs*(mean-median_insert(z,count,center+signs*k*mad,np))
    scale=1.
    while hazard(scale)>0 and scale<1048576:
        scale*=2
    if hazard(scale)>0:
        critical=None
    else:
        lo,hi=0.,scale
        for _ in range(45):
            midpoint=(lo+hi)/2
            if hazard(midpoint)<=0:
                hi=midpoint
            else:
                lo=midpoint
        critical=hi
    if seen and abs(hazard(0.)-abs(seen))>mad*1e-10:
        raise ValueError("Original support median changed")
    full=None
    finite=np.isfinite(unknown)
    if finite.all():
        full=dict(excludedPixelCount=count,excludedAbsDistanceFromObservedMedianMadP90=float(np.quantile(np.abs(unknown-center)/mad,.90)),
                  excludedAbsDistanceFromObservedMedianMadMax=float(np.max(np.abs(unknown-center)/mad)),
                  fractionBeyondTwoObservedMad=float(np.mean(np.abs(unknown-center)>2*mad)))
    return dict(observedRimMedian=center,observedMad=mad,minBoundForZeroMad=critical,fullAnnulusUnknownPixelCheck=full,
                signAtBound={str(k):bool(hazard(k)>0) for k in (.5,1.,2.,3.,5.)})

def main():
    directory=Path(sys.argv[1])
    raw=(PREVIOUS/"verifica.py").read_bytes()
    baseline=(PREVIOUS/"riscontro.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN or sha256(baseline).hexdigest()!=REPORT:
        raise ValueError("Previous sharp-bound evidence differs")
    text=raw.decode()
    boundary="fullRimSignCheckContrast=full)"
    if text.count(boundary)!=1:
        raise ValueError("Fixed photometric model boundary differs")
    text=text.replace(boundary,"fullRimSignCheckContrast=full, tipping=sensitivity(z,mean,seen,values[rim&~bb],np))")
    code,marker,_=text.partition("    with (directory / \"riscontro.json\").open")
    if not marker:
        raise ValueError("Prior output boundary differs")
    # Ensure no bounded-rim math depends on a product's native DN scale.
    def exercise(np):
        z=np.array([1.,2.,4.,5.])
        for n in (1,2,4,7):
            for value in (0.,1.,1.5,2.,3.,5.,6.):
                assert median_insert(z,n,value,np)==np.median(np.r_[z,np.repeat(value,n)])
    runtime,support,archive=sys.argv[2:]
    sys.path[0:0]=[support,runtime]
    import numpy as np
    exercise(np)
    scope={"__file__":str(PREVIOUS/"verifica.py"),"sensitivity":sensitivity}
    exec(compile(code+"    return result\n",scope["__file__"],"exec"),scope)
    enriched=scope["main"]()
    items=[]
    for row in enriched["rows"]:
        for name,value in row["bounds"].items():
            result=value.pop("tipping")
            product=("MUSE" if name.startswith("MUSE-") else "DeMCELS" if name.startswith("LMC_") else
                     "WFPC2" if name.startswith("u5") else "WFC3")
            items.append(dict(product=product,image=name,radius=row["radius"],pair=row["pair"],**result))
    if enriched!=json.loads(baseline) or len(items)!=396:
        raise ValueError("Historical 396-contrast report did not replay exactly")
    by_product={}
    for product in ("MUSE","DeMCELS","WFPC2","WFC3"):
        subset=[item for item in items if item["product"]==product]
        finite=[item["minBoundForZeroMad"] for item in subset if item["minBoundForZeroMad"] is not None]
        by_product[product]=dict(n=len(subset),finiteTippingPoints=len(finite),
                                 medianTippingMad=float(np.median(finite)),
                                 tippingP10Mad=float(np.quantile(finite,.1)),tippingP90Mad=float(np.quantile(finite,.9)),
                                 signsRetained={str(k):sum(item["signAtBound"][str(k)] for item in subset)
                                                for k in (.5,1.,2.,3.,5.)},
                                 fullAnnulusChecks=sum(item["fullAnnulusUnknownPixelCheck"] is not None for item in subset))
    data=dict(schema="BKL046_30DOR_BOUNDED_RIM_TIPPING_V1",historicalReportSha256=REPORT,byProduct=by_product,
              cases=items,assumedUnknownValueRadius="symmetric around measured annulus median, units of unscaled MAD",
              boundOnUnknownsEmpiricallyQualified=False,absolutePhotometryQualified=False,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(by_product))

if __name__=="__main__":
    main()
