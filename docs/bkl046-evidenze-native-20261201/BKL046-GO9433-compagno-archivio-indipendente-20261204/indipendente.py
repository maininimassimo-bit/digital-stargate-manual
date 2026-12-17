"""Register the GO-9433 control field locally to an independent F606W mosaic."""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import urllib.request
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEPTH=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
GEOMETRY="5570d6c298d38979bf697e3b54c40cebcc623dd9890858270878a1ef10dea2a1"
URL="https://archive.stsci.edu/pub/hlsp/deep47tuc/hlsp_deep47tuc_hst_acs_47tuc_f606w_v1_drz.fits"
ETAG='"1a1a0440-4f7152a3f2d80"'
BYTE_LENGTH=437912640
ROWS=(5710,6070)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def window(start,end,fetch):
    path=HERE/"deep47tuc-f606w-strip.bin"
    if not path.exists():
        need(fetch,"Independent strip missing")
        target=URL+f"?dsg-range={start}-{end}"
        req=urllib.request.Request(target,headers={"Range":f"bytes={start}-{end}",
                                                  "If-Match":ETAG,"Accept-Encoding":"identity"})
        with urllib.request.urlopen(req,timeout=45) as response:
            need(response.status==206 and response.headers["ETag"]==ETAG and
                 response.headers["Content-Range"]==f"bytes {start}-{end}/{BYTE_LENGTH}",
                 "Independent data transport changed")
            raw=response.read(end-start+2)
        need(len(raw)==end-start+1,"Truncated independent strip")
        with path.open("xb") as file:
            file.write(raw)
    raw=path.read_bytes()
    need(len(raw)==end-start+1,"Independent strip length mismatch")
    return raw


def main():
    report=Path(sys.argv[1])
    raw_geo=(HERE/"geometria.json").read_bytes()
    need(sha256(raw_geo).hexdigest()==GEOMETRY,"Target positions changed")
    result=json.loads(raw_geo)
    tools=runpy.run_path(str(HERE/"geometria.py"))
    pin=tools["pinned"]
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np

    header_raw=pin(DEPTH/"drz-primary-header.fits","deepHeader")
    h=fits.Header.fromstring(header_raw.decode("ascii"),sep="")
    need(h["BITPIX"]==-32 and h["NAXIS"]==2 and h.get("BZERO",0)==0 and h.get("BSCALE",1)==1,
         "Unexpected mosaic data layout")
    start=len(header_raw)+4*h["NAXIS1"]*ROWS[0]
    end=len(header_raw)+4*h["NAXIS1"]*ROWS[1]-1
    strip=window(start,end,"fetch" in sys.argv[2:])
    image=np.frombuffer(strip,dtype=">f4").reshape(ROWS[1]-ROWS[0],h["NAXIS1"])
    catalog=np.loadtxt(io.BytesIO(pin(DEPTH/"catalog.txt","deepCatalogue")),comments="#")
    points=catalog[:,1:3]-1
    match_path=BASE/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json"
    sources=json.loads(pin(match_path,"shortMatch"))["sources"]
    sources=[r for r in sources if not(r["firstCoreFlags"]|r["secondCoreFlags"])]
    target_id=result["sourceOrdinal"]
    origin=np.asarray(sources[target_id]["first"])
    chip=sources[target_id]["sourceExtension"]
    near=[(i,r["first"]) for i,r in enumerate(sources) if r["sourceExtension"]==chip and
          25<=np.linalg.norm(np.asarray(r["first"])-origin)<=650 and r["firstPeakAboveSky"]>=400]
    photo=BASE/"bkl046-ngc104-go9433-fits-v756"/"j6mf01b0q_flt.fits"
    pin(photo,"shortFits")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(h)
        with fits.open(photo,memmap=True) as hd:
            ref=WCS(hd["SCI",chip].header,fobj=hd)
            guesses=mosaic.all_world2pix(ref.all_pix2world([r[1] for r in near],0),0)

    def peak(point, radius):
        x,y=np.rint(point).astype(int)
        yy=y-ROWS[0]
        need(radius<=x<image.shape[1]-radius and radius<=yy<image.shape[0]-radius,
             "Search outside archived strip")
        stamp=image[yy-radius:yy+radius+1,x-radius:x+radius+1].astype(np.float64)
        need(np.isfinite(stamp).all(),"Nonfinite independent pixels")
        iy,ix=np.unravel_index(stamp.argmax(),stamp.shape)
        return dict(x=int(x+ix-radius),y=int(y+iy-radius),maximum=float(stamp[iy,ix]),
                    median=float(np.median(stamp)),atBorder=bool(min(ix,iy)==0 or max(ix,iy)==2*radius))

    clean=(catalog[:,3]>13)&(catalog[:,3]<24)&(catalog[:,4]>0)&(catalog[:,4]<.1)
    good_points=points[clean]
    candidates=[]
    for (ordinal,_),guess in zip(near,guesses,strict=True):
        delta=good_points-guess
        supported=delta[np.linalg.norm(delta,axis=1)<=16]
        candidates.append((ordinal,supported))
    votes=Counter(tuple(map(int,point)) for ordinal,deltas in candidates if ordinal%3
                  for point in np.rint(deltas))
    voted=np.asarray(votes.most_common(1)[0][0],dtype=float) if votes else np.array([0.,0.])

    def assigned(seed,training):
        values=[]
        for ordinal,options in candidates:
            if bool(ordinal%3)!=training or not len(options):
                continue
            distances=np.linalg.norm(options-seed,axis=1)
            i=int(distances.argmin())
            if distances[i]<=2 and np.count_nonzero(distances<=2)==1:
                values.append(options[i])
        return np.asarray(values)

    train=assigned(voted,True)
    shift=np.median(train,axis=0) if len(train) else voted
    hold=assigned(shift,False)
    p90=float(np.quantile(np.linalg.norm(hold-shift,axis=1),.9)) if len(hold) else None
    accepted=bool(len(train)>=8 and len(hold)>=4 and p90<=1.5)
    predictions=np.asarray(result["deep47TucProjectedPositions"])+shift
    raw_support=[]
    for point in result["deep47TucProjectedPositions"]:
        x,y=np.rint(point).astype(int)
        yy=y-ROWS[0]
        tile=image[yy-10:yy+11,x-10:x+11]
        need(tile.shape==(21,21),"Local support window outside strip")
        raw_support.append(dict(nonzero=int(np.count_nonzero(np.isfinite(tile)&(tile!=0))),
                                finite=int(np.count_nonzero(np.isfinite(tile))),pixels=tile.size))
    measurements=[]
    if accepted:
        for i,point in enumerate(predictions):
            nearest=int(np.argmin(np.linalg.norm(points-point,axis=1)))
            found=peak(point,4)
            measurements.append(dict(index=i,registeredPosition=point.tolist(),localMaximum=found,
              distanceFromExpected=float(np.linalg.norm(np.array([found["x"],found["y"]])-point)),
              nearestCatalogueDistance=float(np.linalg.norm(points[nearest]-point)),
              nearestCatalogueId=int(catalog[nearest,0])))
    evidence=dict(schema="BKL046_GO9433_INDEPENDENT_F606W_MOSAIC_SCREEN_V1",
                  geometrySha256=GEOMETRY,stripSha256=sha256(strip).hexdigest(),
                  byteRange=[start,end],etag=ETAG,localRegistrationQualified=accepted,candidateShortAnchors=len(near),modalTrainingOffsetVotes=max(votes.values(),default=0),
                  training=len(train),
                  heldOut=len(hold),heldOutP90Pixels=p90,medianShiftPixels=shift.tolist(),
                  rawUnregisteredPixelSupport=raw_support,measurements=measurements,independentCompanionConfirmed=False,
                  nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(evidence,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(evidence))


if __name__=="__main__":
    main()