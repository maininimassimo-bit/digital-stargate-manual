"""Register the independently obtained Deep47Tuc strip using withheld HSC anchors."""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from math import cos,radians
from pathlib import Path
import sys
import urllib.request
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-GO9433-picchi-HSC-programmi-indipendenti-20261204"
ASTROMETRY=BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"
HEADER=Path("O:/BKL046-ACS11677-DEEP47TUC-v1/drz-primary-header.fits")
PINS={"header":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
      "hsc":"483f658534a6844eeafeccfdfc4e5a3d6ffc9e5a5169808dae65da34deff470b",
      "astrometry":"a288d36efb9c8e8013a8a3e75df4e643c3bafd98413efa225211c3e08c1d797c",
      "candidates":"aa7d954b8c5ff16fd85ffaa729382de856d19af46c8f68a6bb4dfe00fa152bc5"}
URL="https://archive.stsci.edu/pub/hlsp/deep47tuc/hlsp_deep47tuc_hst_acs_47tuc_f606w_v1_drz.fits"
ETAG='"1a1a0440-4f7152a3f2d80"'
TOTAL=437912640
ROWS=(3750,4600)
COLS=(2515,3365)
CENTER=(5.59616,-72.07365)
MATCH=1.5
SEARCH=40
NULLS=((9,0),(-9,0),(0,9),(0,-9),(13,13),(-13,13),(13,-13),(-13,-13))


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,key):
    raw=path.read_bytes()
    need(digest(raw)==PINS[key],"Input pin changed: "+key)
    return raw


def strip(width,header_size):
    start=header_size+ROWS[0]*width*4
    end=header_size+ROWS[1]*width*4-1
    path=HERE/"deep47tuc-f606w-core-strip.bin"
    if not path.exists():
        target=URL+f"?dsg-range={start}-{end}"
        request=urllib.request.Request(target,headers={"Range":f"bytes={start}-{end}",
                    "If-Match":ETAG,"Accept-Encoding":"identity"})
        with urllib.request.urlopen(request,timeout=45) as response:
            need(response.status==206 and response.headers["ETag"]==ETAG and
                 response.headers["Content-Range"]==f"bytes {start}-{end}/{TOTAL}","Independent transport mismatch")
            raw=response.read(end-start+2)
        need(len(raw)==end-start+1,"Truncated independent strip")
        with path.open("xb") as file:
            file.write(raw)
    raw=path.read_bytes()
    need(len(raw)==end-start+1,"Stored strip length mismatch")
    need(digest(raw)=="c504ba1fa5eb97ac380d7ae9d187a7d256019141568211828fda6cac5516f991","Stored strip pin mismatch")
    return raw,(start,end)


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    from scipy.ndimage import maximum_filter, gaussian_filter
    from scipy.spatial import cKDTree

    header_raw=read(HEADER,"header")
    h=fits.Header.fromstring(header_raw.decode("ascii"),sep="")
    need(h["PROPOSID"]==11677 and h["BITPIX"]==-32 and h.get("BZERO",0)==0 and h.get("BSCALE",1)==1,
         "Unexpected mosaic encoding")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        wcs=WCS(h)
    raw,byte_range=strip(h["NAXIS1"],len(header_raw))
    sub=np.frombuffer(raw,dtype=">f4").reshape(ROWS[1]-ROWS[0],h["NAXIS1"])[:,COLS[0]:COLS[1]].astype(float)
    offset=np.array([COLS[0],ROWS[0]])
    astrometry=json.loads(read(ASTROMETRY/"riscontro-fit-locale.json","astrometry"))
    records=json.loads(read(OLD/"riscontro.json","candidates"))["rows"]
    scale=np.array([3600*cos(radians(CENTER[1])),3600])
    positions=np.array([np.asarray(row["skyDegrees"])+np.asarray(astrometry["registration"][row["visit"]]["translationArcsec"])/scale
                        for row in records if row["disposition"]=="UNRESOLVED"])
    targets=wcs.all_world2pix(positions,0)-offset
    need(np.all((targets>SEARCH+10)&(targets<sub.shape[0]-SEARCH-10)),"Unresolved position outside saved strip")
    sample_checks=[]
    for x,y in np.rint(targets).astype(int):
        stamps=sub[y-10:y+11,x-10:x+11]
        sample_checks.append(dict(finite=int(np.isfinite(stamps).sum()),nonzero=int(np.count_nonzero(stamps))))

    catalog=csv.DictReader(io.StringIO(read(ASTROMETRY/"hsc-astrometria.csv","hsc").decode("utf-8-sig")))
    rows=[row for row in catalog if row["AbsCorr"]=="Y" and
          (row["A_F606W_N"] or "0").isdigit() and int(row["A_F606W_N"] or 0)>=4 and row["A_F606W"]]
    sky=np.array([[float(row["MatchRA"]),float(row["MatchDec"])] for row in rows])
    pixels=wcs.all_world2pix(sky,0)-offset
    anchors=[]
    for row,(x,y) in zip(rows,pixels,strict=True):
        if not (SEARCH+15 < x < sub.shape[1]-SEARCH-15 and SEARCH+15 < y < sub.shape[0]-SEARCH-15):
            continue
        if np.linalg.norm(targets-np.array([x,y]),axis=1).min()<55:
            continue
        anchors.append((float(row["A_F606W"]),int(row["MatchID"]),x,y))
    anchors.sort()
    anchors=anchors[:90]
    need(len(anchors)>=18,"Incomplete independent anchor catalogue")
    pts=np.array([row[2:] for row in anchors])
    held=(np.arange(len(pts))%3)==0
    differential=gaussian_filter(sub,1.0)-gaussian_filter(sub,4.0)
    maximum=(differential==maximum_filter(differential,size=5)) & np.isfinite(differential)
    maximum[:8]=False
    maximum[-8:]=False
    maximum[:,:8]=False
    maximum[:,-8:]=False
    yy,xx=np.nonzero(maximum)
    pick=np.argsort(differential[yy,xx],kind="stable")[-4000:]
    peaks=np.column_stack((xx[pick],yy[pick]))
    tree=cKDTree(peaks)

    def match(indices,shift,excluded=()):
        dis,near=tree.query(pts[indices]+shift)
        proposals=sorted((float(d),int(i),int(j)) for d,i,j in zip(dis,indices,near) if d<=MATCH)
        used=set(excluded)
        result=[]
        for d,i,j in proposals:
            if j not in used:
                used.add(j)
                result.append((i,j,d))
        return result

    histogram=Counter()
    for i,neighbors in zip(np.flatnonzero(~held),tree.query_ball_point(pts[~held],SEARCH),strict=True):
        for j in neighbors:
            histogram[tuple(np.rint(peaks[j]-pts[i]).astype(int))]+=1
    need(histogram,"No translation candidates")
    training=np.flatnonzero(~held)
    withheld=np.flatnonzero(held)
    evaluated=[]
    for seed,_ in histogram.most_common(100):
        fit=match(training,seed)
        if fit:
            shift=np.median([peaks[j]-pts[i] for i,j,_ in fit],axis=0)
            fit=match(training,shift)
            evaluated.append((len(fit),sum(row[2] for row in fit),tuple(shift),fit))
    need(evaluated,"No independent registration solutions")
    count,_,shift,train=sorted(evaluated,key=lambda row:(-row[0],row[1],row[2]))[0]
    used={j for _,j,_ in train}
    test=match(withheld,shift,used)
    null=[len(match(withheld,np.asarray(shift)+alternative,used)) for alternative in NULLS]
    p90=float(np.quantile([row[2] for row in test],.9)) if test else None
    qualified=count>=8 and len(test)>=4 and p90<=1.5 and len(test)>max(null)
    data=dict(schema="BKL046_GO9433_DEEP47TUC_HSC_REGISTRATION_V1",pins=PINS,
              independentStripSha256=digest(raw), independentProductUrl=URL, ifMatchEtag=ETAG, byteRange=byte_range,
              candidateWindows=sample_checks, candidateMosaicPixelPositions=(targets+offset).tolist(),
              trainingAnchors=count, heldOutAnchors=len(test), eligibleAnchors=len(anchors),
              heldOutP90Pixels=p90, heldOutCountsForAlternativeTranslations=null, translationPixels=list(shift),
              independentRegistrationQualified=qualified, independentCompanionQualified=False,
              closureCount=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(data,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(data))


if __name__=="__main__":
    main()
