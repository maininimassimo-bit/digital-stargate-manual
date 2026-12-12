"""Attribute M20 guard-footprint exclusions to mask bits without accepting pixels."""
from collections import Counter
import json
from hashlib import sha256
import math
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
from scipy.ndimage import maximum_filter

PINS = {
    "misura.py":"571d9f5eab51f064b4ca17364a1cca1511c71bece463496fb997b7157b8b4722",
    "large":"279331b0f3d271ad9eb5a8d2ec51d94fc10eeffb9c653868155792d621fd66a5",
    "extended":"7321a65014d7305ccb6fdd301f33788dbcfe2cbc48e443b2ed003eded630c9c3",
}
y,x=np.mgrid[-12:13,-12:13]
distance=x*x+y*y
aperture=distance<=49
sky=(distance>=64)&(distance<=144)
minimum=math.ceil(0.75*np.count_nonzero(sky))
CLEAN=0xffff^2050


def pinned(path,dist):
    assert sha256(path.read_bytes()).hexdigest()==dist,path
    return path


def expanded(indicator, guard):
    return maximum_filter(indicator,size=2*guard+1)[guard:-guard,guard:-guard]


def status(mask,nonfinite,guard,ignore=0):
    bits=mask & np.uint16(0xffff^ignore)
    ap=expanded(nonfinite | ((bits & CLEAN)!=0),guard)
    annulus=expanded(nonfinite | (bits!=0),guard)
    sky_support=int(np.count_nonzero(sky & ~annulus))
    if np.any(ap & aperture):
        outcome="APERTURE_INCOMPLETE"
    elif sky_support<minimum:
        outcome="SKY_SUPPORT"
    else:
        outcome="PASSED_PIXEL_SUPPORT"
    return outcome,sky_support


def inspect_pair(engine, ids, left, right, catalogue, geometry, core, aper, known, ext):
    stars,_,rejected=engine["baseline"](left,right,catalogue,geometry,core,aper)
    assert len(stars)==known["pairedStars"] and rejected==known["baselineExclusions"]
    small,ldq,lwcs,_=left
    large,rdq,rwcs,_=right
    out=[]
    for guard in (1,2):
        bad_ap, bad_sky, gained = Counter(), Counter(), Counter()
        seen=Counter()
        rows=[]
        for r in stars:
            p, lc=core["centroid"](small,ldq,r["peak"])
            q,_=core["centroid"](large,rdq,np.asarray(rwcs.world_to_pixel(lwcs.pixel_to_world(*lc))))
            xs,ys=map(int,p)
            xt,yt=map(int,q)
            margin=12+guard
            if not (margin<=xs<small.shape[1]-margin and margin<=ys<small.shape[0]-margin
                    and margin<=xt<large.shape[1]-margin and margin<=yt<large.shape[0]-margin):
                seen["OUTSIDE_FOOTPRINT"]+=1
                continue
            left_mask=core["image_stamp"](ldq,p,margin)
            right_mask=core["image_stamp"](rdq,q,margin)
            mask=left_mask|right_mask
            nonfinite=~np.isfinite(core["image_stamp"](small,p,margin)) | ~np.isfinite(core["image_stamp"](large,q,margin))
            outcome,n=status(mask,nonfinite,guard)
            seen[outcome]+=1
            if outcome=="PASSED_PIXEL_SUPPORT":
                continue
            relief=[]
            contributors=[]
            for bit in range(16):
                value=1<<bit
                has=expanded((mask & value)!=0,guard)
                if outcome=="APERTURE_INCOMPLETE" and value & CLEAN and np.any(has & aperture):
                    bad_ap[bit]+=1
                    contributors.append(bit)
                if outcome=="SKY_SUPPORT" and np.any(has & sky):
                    bad_sky[bit]+=1
                    contributors.append(bit)
                if np.any(has) and status(mask,nonfinite,guard,value)[0]=="PASSED_PIXEL_SUPPORT":
                    relief.append(bit)
                    gained[bit]+=1
            rows.append(dict(id=r["gaiaSource"],outcome=outcome,skyPixels=n,
                             contributingBits=contributors,individuallySufficientToChangeOutcome=relief))
        assert sum(seen.values())==len(stars)
        prior=known if guard==1 else ext
        if prior.get("comparison"):
            for f in prior["comparison"]["folds"]:
                assert seen["PASSED_PIXEL_SUPPORT"] >= f["commonPhotometricTrain"]+f["commonPhotometricTest"]
                assert seen["SKY_SUPPORT"] == f["excluded"].get("PAIR_SKY_SUPPORT",0)
                assert seen["APERTURE_INCOMPLETE"] == f["excluded"].get("PAIR_APERTURE_INCOMPLETE",0)
        out.append(dict(guardPixels=guard,counts=dict(sorted(seen.items())),
                        apertureBitsAmongApertureFailures=dict(sorted(bad_ap.items())),
                        skyBitsAmongSkyFailures=dict(sorted(bad_sky.items())),
                        hypotheticalPixelSupportReliefBySingleBit=dict(sorted(gained.items())),
                        excludedStars=rows))
    return dict(referenceIds=ids,pairedStars=len(stars),results=out)


def main(root,output):
    large=root/"BKL046-MARS-ZTF-M20-copertura-1800-20261206"
    ext=root/"BKL046-MARS-ZTF-M20-kernel-esteso-20261206"
    base=runpy.run_path(str(pinned(large/"misura.py",PINS["misura.py"])))
    known=json.loads(pinned(large/"riscontro.json",PINS["large"]).read_bytes())
    extended=json.loads(pinned(ext/"riscontro.json",PINS["extended"]).read_bytes())
    parent={tuple(r["referenceIds"]):r["wideFootprint"] for r in known["pairs"]}
    variants={tuple(r["referenceIds"]):r["wideFootprint"] for r in extended["pairs"]}

    def loader(path):
        reader=runpy.run_path(path)
        if Path(path).name=="misura-coppie.py":
            reader["measure_pair"]=lambda ids,left,right,catalogue,geometry,core,aper,_m,_s:inspect_pair(
                reader,ids,left,right,catalogue,geometry,core,aper,parent[tuple(ids)],variants[tuple(ids)])
        return reader

    base["run"].__globals__["runpy"]=SimpleNamespace(run_path=loader)
    with tempfile.TemporaryDirectory(prefix="m20-mask-attribution-") as work:
        staging=Path(work)/"stage.json"
        base["run"](root,large,staging)
        pairs=json.loads(staging.read_bytes())["pairs"]
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_MASK_BIT_SUPPORT_ATTRIBUTION_V1","sourcePins":PINS,
                   "skyMinimumPixels":minimum,"skyAnnulusPixels":[8,12],"largestAperturePixels":7,
                   "counterfactualTestsOnlyChangeMaskBits":True,"baselineMaskAndAcceptanceUnchanged":True,
                   "nativePixInsightExecution":False,"pairs":pairs},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
