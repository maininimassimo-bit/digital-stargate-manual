"""Check Deep47Tuc catalogue detector coordinates independently of celestial WCS."""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={
 "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
 "header":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
 "strip":"c504ba1fa5eb97ac380d7ae9d187a7d256019141568211828fda6cac5516f991",
 "hsc":"483f658534a6844eeafeccfdfc4e5a3d6ffc9e5a5169808dae65da34deff470b",
}
OFFSET=(2515,3750)
TOLERANCE=1.5
MAX_TRANSLATION=125


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from scipy.ndimage import maximum_filter,gaussian_filter
    from scipy.spatial import cKDTree

    original=read(BASE/"BKL046-GO9433-Deep47Tuc-blend-HSC-20261204"/"deep47tuc-f606w-core-strip.bin","strip")
    strip=np.frombuffer(original,">f4").reshape(850,10510)[:,2515:3365].astype(float)
    smooth=gaussian_filter(strip,1)-gaussian_filter(strip,4)
    yy,xx=np.nonzero(np.isfinite(smooth)&(smooth==maximum_filter(smooth,5)))
    indices=np.argsort(smooth[yy,xx],kind="stable")[-4000:]
    maxima=np.column_stack((xx[indices],yy[indices]))
    peaks=cKDTree(maxima)
    catalogue=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    xy=catalogue[:,1:3]-1-OFFSET
    interior=np.all((xy>50)&(xy<800),axis=1)
    native=xy[interior]
    d, peak_indices=peaks.query(native)
    neighbors=np.bincount(peak_indices,minlength=len(maxima))
    matched=(d<=TOLERANCE)&(neighbors[peak_indices]==1)
    translated={}
    for shift in ((0,0),(7,0),(-7,0),(0,7),(0,-7)):
        errors,_=peaks.query(native+shift)
        translated[str(shift)]=int(np.count_nonzero(errors<=TOLERANCE))

    header=Header.fromstring(read(DEEP/"drz-primary-header.fits","header").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        wcs=WCS(header)
    hsc=csv.DictReader(io.StringIO(read(BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"hsc-astrometria.csv",
                                       "hsc").decode("utf-8-sig")))
    rows=sorted((row for row in hsc if row["A_F606W"] and int(row["A_F606W_N"] or 0)>=4 and row["AbsCorr"]=="Y"),
                key=lambda row:float(row["A_F606W"]))
    projected=wcs.all_world2pix([[float(row["MatchRA"]),float(row["MatchDec"])] for row in rows],0)-OFFSET
    interior_hsc=projected[np.all((projected>MAX_TRANSLATION+10)&(projected<850-MAX_TRANSLATION-10),axis=1)][:90]
    withheld=np.arange(len(interior_hsc))%3==0
    destination=xy[np.all((xy>0)&(xy<850),axis=1)]
    position_tree=cKDTree(destination)
    votes=Counter(tuple(np.rint(destination[j]-point).astype(int))
                  for point in interior_hsc[~withheld] for j in position_tree.query_ball_point(point,MAX_TRANSLATION))

    def associations(indices,shift,excluded=()):
        d,j=position_tree.query(interior_hsc[indices]+shift)
        used=set(excluded)
        result=[]
        for distance,i,which in sorted(zip(d,indices,j)):
            if distance<=TOLERANCE and which not in used:
                used.add(which)
                result.append((distance,i,which))
        return result

    train=np.flatnonzero(~withheld)
    test=np.flatnonzero(withheld)
    trials=[]
    for seed,_ in votes.most_common(160):
        initial=associations(train,seed)
        if not initial:
            continue
        shift=tuple(np.median([destination[j]-interior_hsc[i] for _,i,j in initial],axis=0))
        fit=associations(train,shift)
        trials.append((len(fit),sum(row[0] for row in fit),shift,fit))
    count,_,shift,fit=sorted(trials,key=lambda value:(-value[0],value[1],value[2]))[0]
    held=associations(test,shift,{j for _,_,j in fit})
    result=dict(schema="BKL046_DEEP47TUC_CATALOGUE_PIXEL_ORIGIN_V1",pins=PINS,
                nativeEntries=len(native),nativeNearestWithinRadius=translated["(0, 0)"],
                uniqueNearestWithinRadius=int(np.count_nonzero(matched)),nativeMedianNearestPixels=float(np.median(d)),
                shiftedNearbyCounts=translated,tolerancePixels=TOLERANCE,
                hscTranslationSearchPixels=MAX_TRANSLATION,hscTrainingMatches=count,hscHeldOutMatches=len(held),
                hscEligible=len(interior_hsc),hscTranslationPixels=list(shift),
                hscCelestialAlignmentQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
