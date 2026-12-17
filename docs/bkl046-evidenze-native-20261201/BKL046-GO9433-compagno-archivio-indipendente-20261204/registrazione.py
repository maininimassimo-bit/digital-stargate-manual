"""Register direct science pixels across independent GO-9433 and GO-11677 data."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"geometryCode":"68c975c7e7fa67a835b051b7f1ab2424280b77112ffd6fa36c182b65c234457f",
      "geometry":"5570d6c298d38979bf697e3b54c40cebcc623dd9890858270878a1ef10dea2a1",
      "strip":"0ad312f45b6489dcd0f334de4f6b5cac7e4fb257dd1b98c9478307a04f046569"}
ROWS=(5710,6070)
OFFSETS=(-112,-56,0,56,112)
RADIUS=16
MAX_SHIFT=25


def need(ok,message):
    if not ok:
        raise ValueError(message)


def verify(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],f"Input pin changed: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    verify(HERE/"geometria.py","geometryCode")
    geo=runpy.run_path(str(HERE/"geometria.py"))
    pins=geo["pinned"]
    wide=len(sys.argv)>2 and sys.argv[2]=="wide"
    radius,max_shift=(28,34) if wide else (RADIUS,MAX_SHIFT)
    targets=json.loads(verify(HERE/"geometria.json","geometry"))["deep47TucProjectedPositions"]
    strip=verify(HERE/"deep47tuc-f606w-strip.bin","strip")
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    from scipy.ndimage import gaussian_filter,map_coordinates
    from scipy.signal import fftconvolve

    header=fits.Header.fromstring(pins(DEEP/"drz-primary-header.fits","deepHeader").decode("ascii"),sep="")
    deep=np.frombuffer(strip,dtype=">f4").reshape(ROWS[1]-ROWS[0],header["NAXIS1"])
    short_path=BASE/"bkl046-ngc104-go9433-fits-v756"/"j6mf01b0q_flt.fits"
    pins(short_path,"shortFits")
    controls=json.loads(pins(BASE/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json","shortMatch"))
    target=[row for row in controls["sources"] if not(row["firstCoreFlags"]|row["secondCoreFlags"])][567]
    chip=target["sourceExtension"]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(header)
        with fits.open(short_path,memmap=True) as hd:
            short=hd["SCI",chip].data.astype(np.float64)
            dq=hd["DQ",chip].data
            ref=WCS(hd["SCI",chip].header,fobj=hd)

    pivot=np.rint(targets[0]).astype(int)
    def correlate(left,right):
        return fftconvolve(left,right[::-1,::-1],mode="valid")

    # Verify the sign and pixel origin before examining disjoint real-image tiles.
    sample=deep[35:94,2510:2569].astype(np.float64)
    control=sample[12:35,21:44]
    control=control-control.mean()
    # The unnormalized numerator need not peak exactly at the injected copy.
    ones=np.ones(control.shape)
    norm=correlate(sample*sample,ones)-correlate(sample,ones)**2/control.size
    check=correlate(sample,control)/np.sqrt(np.maximum(norm,1e-20)*np.sum(control*control))
    recovered=np.unravel_index(check.argmax(),check.shape)
    need(recovered==(12,21) and abs(float(check[recovered])-1)<1e-9,"Correlation sign or origin control")
    tile_results=[]
    for ix,iy in product(range(len(OFFSETS)), repeat=2):
        ox,oy=OFFSETS[ix],OFFSETS[iy]
        if max(abs(ox),abs(oy))<56:
            continue
        x,y=pivot+np.array([ox,oy])
        a=np.arange(-radius,radius+1)
        gx,gy=np.meshgrid(x+a,y+a)
        flat=np.column_stack((gx.ravel(),gy.ravel()))
        source=ref.all_world2pix(mosaic.all_pix2world(flat,0),0,quiet=True,maxiter=30,tolerance=1e-5)
        sx,sy=source.T
        if not np.isfinite(source).all() or sx.min()<1 or sy.min()<1 or sx.max()>short.shape[1]-2 or sy.max()>short.shape[0]-2:
            continue
        coords=np.array([sy,sx])
        mask=map_coordinates(dq,coords,order=0).reshape(gx.shape)
        good=mask==0
        if good.mean()<.85:
            continue
        template=map_coordinates(short,coords,order=1).reshape(gx.shape)
        r=radius+max_shift
        probe=deep[y-ROWS[0]-r:y-ROWS[0]+r+1,x-r:x+r+1].astype(np.float64)
        need(probe.shape==(2*r+1,2*r+1) and np.isfinite(probe).all(),"Mosaic probe outside strip")
        if not np.isfinite(template).all():
            continue

        def structure(tile,valid=None):
            reference=tile[valid] if valid is not None else tile
            median=np.median(reference)
            scale=np.quantile(np.abs(reference-median),.75)
            if scale<=0:
                return None
            value=np.arcsinh((tile-median)/scale)
            if valid is not None:
                value[~valid]=0.
            return value-gaussian_filter(value,3)

        t=structure(template,good)
        m=structure(probe)
        if t is None or m is None:
            continue
        t=np.where(good,t-t[good].mean(),0.)
        weights=good.astype(float)
        n=weights.sum()
        field_norm=correlate(m*m,weights)-correlate(m,weights)**2/n
        denom=np.sqrt(np.maximum(field_norm,1e-20)*np.sum(t*t))
        if not np.isfinite(denom).all() or np.any(denom<=0):
            continue
        scores=correlate(m,t)/denom
        iy0,ix0=np.unravel_index(scores.argmax(),scores.shape)
        ledge=min(iy0,ix0)==0 or max(iy0,ix0)==2*max_shift
        others=scores.copy()
        others[max(0,iy0-3):iy0+4,max(0,ix0-3):ix0+4]=-np.inf
        refined=[]
        for i,j,w in ((iy0,ix0,scores[iy0,max(ix0-1,0):ix0+2]),
                      (ix0,iy0,scores[max(iy0-1,0):iy0+2,ix0])):
            if not ledge and len(w)==3 and w[0]-2*w[1]+w[2]<0:
                refined.append(float(.5*(w[0]-w[2])/(w[0]-2*w[1]+w[2])))
            else:
                refined.append(0.)
        dx,dy=ix0-max_shift+refined[0],iy0-max_shift+refined[1]
        top=float(scores[iy0,ix0])
        margin=float(top-others.max())
        tile_results.append(dict(offset=[ox,oy],heldOut=(ix+iy)%3==0,score=top,margin=margin,
                         edge=bool(ledge),shift=[float(dx),float(dy)],accepted=not ledge and top>=.25 and margin>=.055))
    train=[row["shift"] for row in tile_results if row["accepted"] and not row["heldOut"]]
    hold=[row["shift"] for row in tile_results if row["accepted"] and row["heldOut"]]
    shift=np.median(train,axis=0) if train else None
    hdist=np.linalg.norm(np.asarray(hold)-shift,axis=1) if train and hold else None
    p90=float(np.quantile(hdist,.9)) if hdist is not None else None
    qualified=len(train)>=8 and len(hold)>=4 and p90<=1.5
    registered=(np.asarray(targets)+shift).tolist() if qualified else []
    result=dict(schema="BKL046_GO9433_DIRECT_MOSAIC_LOCAL_ALIGNMENT_V1",pins=PINS,
                correlationOriginControlPassed=True,targetExcludedFromFit=True,templateRadius=radius,searchMaxShift=max_shift,tiles=tile_results,trainTiles=len(train),heldOutTiles=len(hold),
                shift=shift.tolist() if shift is not None else None,heldOutP90=p90,qualified=qualified,
                registeredTargets=registered,independentCompanionConfirmed=False,nativeExecutions=0,
                scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("tiles","pins")}))
    print("Tile score range:",min(x["score"] for x in tile_results),max(x["score"] for x in tile_results))


if __name__=="__main__":
    main()