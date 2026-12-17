"""Check MAST Deep47Tuc pixels at five fixed GO-9433 control locations."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"coordinates":"21a53d39ed32034554b14d1a7cb84b4bf62fbc70b8e2f96013ee646982b81094",
      "transport":"d8f312607d19e4df97c3d1c8e30043bdcddaa76579f5e9dd00026e44a73e9f20",
      "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943"}
RADIUS=.15

def sha(raw):
    return sha256(raw).hexdigest()

def verified(file,key):
    raw=file.read_bytes()
    if sha(raw)!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw

def main():
    report=Path(sys.argv[1])
    live="fetch" in sys.argv[2:]
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.ndimage import gaussian_filter,maximum_filter
    from scipy.spatial import cKDTree
    transport=BASE/"BKL046-GO9433-compagno-controllo-567-20261204"/"verifica-pixel.py"
    assert verified(transport,"transport")
    helpers=runpy.run_path(str(transport))
    rows=json.loads(verified(HERE/"coordinate.json","coordinates"))["rows"]
    catalogue=np.loadtxt(io.BytesIO(verified(DEEP/"catalog.txt","catalogue")),comments="#")
    configs={}
    for band,(header_file,pin,tag,total,_,_,offset) in helpers["FORMATS"].items():
        raw=helpers["verified"](header_file,pin)
        hdr=Header.fromstring(raw.decode("ascii"),sep="")
        if hdr["PROPOSID"]!=11677 or hdr["BITPIX"]!=-32 or band not in (hdr["FILTER1"],hdr["FILTER2"]):
            raise ValueError("Unexpected MAST raster identity")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            wcs=WCS(hdr)
        scales=proj_plane_pixel_scales(wcs)*3600
        if not np.allclose(scales,scales[0],rtol=1e-8):
            raise ValueError("Unexpected raster scale")
        configs[band]=(hdr,len(raw),tag,total,offset,float(scales[0]))
    ledger=HERE/"impronte-raster.json"
    previous=json.loads(ledger.read_bytes()) if ledger.exists() else None
    if not live and previous is None:
        raise ValueError("First read needs verified MAST ranges")
    tasks=[]
    for row in rows:
        for band in configs:
            pos=np.asarray(row[band.lower()])
            hdr,size,tag,total,offset,scale=configs[band]
            cx,cy=map(int,np.rint(pos[0]))
            x0,x1=cx-125,cx+126
            y0,y1=cy-125,cy+126
            if not (0<=x0<x1<=hdr["NAXIS1"] and 0<=y0<y1<=hdr["NAXIS2"]):
                raise ValueError("Geometry outside full raster")
            stride=hdr["NAXIS1"]*4
            first,last=size+y0*stride,size+y1*stride-1
            url=f"https://archive.stsci.edu/pub/hlsp/deep47tuc/hlsp_deep47tuc_hst_acs_47tuc_{band.lower()}_v1_drz.fits"
            filename=f"{row['source']}-{band.lower()}-{y0}-{y1}.bin"
            tasks.append((row["source"],band,pos,(x0,x1,y0,y1),url,first,last,tag,total,filename))
    def raster(task):
        source,band,pos,bounds,url,first,last,tag,total,filename=task
        path=HERE/filename
        if live:
            fresh=helpers["fetch"](url,first,last,tag,total)
            if path.exists():
                if fresh!=path.read_bytes():
                    raise ValueError("Local raster differs from MAST bytes")
            else:
                with path.open("xb") as out:
                    out.write(fresh)
        raw=path.read_bytes()
        if len(raw)!=last-first+1:
            raise ValueError("Raster range truncated")
        pin=dict(file=filename,sha256=sha(raw),etag=tag,byteRange=[first,last],url=url,bytes=len(raw))
        if previous is not None and pin!=previous[filename]:
            raise ValueError("Archived local raster fingerprint differs")
        return pin
    with ThreadPoolExecutor(max_workers=4) as pool:
        manifests=list(pool.map(raster,tasks))
    if previous is None:
        encoded=json.dumps({item["file"]:item for item in manifests},sort_keys=True,allow_nan=False,indent=2)+"\n"
        with ledger.open("x", encoding="utf-8", newline="\n") as out:
            out.write(encoded)
    output=[]
    for task,pin in zip(tasks,manifests,strict=True):
        source,band,pos,(x0,x1,y0,y1),url,first,last,tag,total,filename=task
        hdr,_,_,_,offset,scale=configs[band]
        raw=(HERE/filename).read_bytes()
        if sha(raw)!=pin["sha256"]:
            raise ValueError("Raster changed during measurement")
        image=np.frombuffer(raw,">f4").reshape(y1-y0,hdr["NAXIS1"])[:,x0:x1].astype(float)
        origin=np.asarray([x0,y0])
        point=pos-origin
        centre=point[1:].mean(axis=0)
        valid_pixels=np.isfinite(image)&(image!=0)
        smoothed=gaussian_filter(image,1)-gaussian_filter(image,4)
        yy,xx=np.nonzero(np.isfinite(smoothed)&valid_pixels&(smoothed==maximum_filter(smoothed,5)))
        valid=(xx>10)&(yy>10)&(xx<image.shape[1]-10)&(yy<image.shape[0]-10)
        maxima=np.column_stack((xx[valid],yy[valid]))
        strengths=smoothed[yy[valid],xx[valid]]
        tree=cKDTree(maxima)
        cp=catalogue[:,1:3]-1+offset-origin
        bright=(catalogue[:,3]<24) if band=="F606W" else (catalogue[:,5]<24)
        keep=np.all((cp>12)&(cp<np.array(image.shape[::-1])-12),axis=1)&bright
        keep&=np.linalg.norm(cp[:,None]-point[None],axis=2).min(axis=1)>11
        dd,indices=tree.query(cp[keep])
        unique=np.bincount(indices,minlength=len(maxima))[indices]==1
        check=(dd<=2)&unique

        near=np.linalg.norm(maxima[:,None,:]-point[None,1:,:],axis=2)*scale
        common=(near.max(axis=1)<=RADIUS)
        best=int(np.argmin(near.max(axis=1)))
        primary_dist=float(tree.query(point[0])[0])
        rcx,rcy=np.rint(centre).astype(int)
        stamp=valid_pixels[rcy-5:rcy+6,rcx-5:rcx+6]
        count_local=int(check.sum())
        qualified=bool(count_local>=5 and primary_dist<=2 and stamp.shape==(11,11) and stamp.all())
        gy,gx=np.indices(smoothed.shape)
        radial=np.hypot(gx-centre[0],gy-centre[1])
        ring=smoothed[(radial>=12)&(radial<=23)&valid_pixels]
        scatter=float(np.median(np.abs(ring-np.median(ring)))*1.4826)
        both=[]
        for i in np.flatnonzero(common):
            d0=float(np.linalg.norm(maxima[i]-point[0])*scale)
            both.append(dict(pixel=(maxima[i]+origin).tolist(), distancesArcsec=near[i].tolist(),
                             separatedFromPrimaryArcsec=d0,filteredContrast=float(strengths[i]),
                             filterContrastOverLocalMad=float(strengths[i]/scatter) if scatter>0 else None))
        output.append(dict(source=source,filter=band,pin=pin,registrationQualified=qualified,
                           localReferences=int(keep.sum()),localReferencesMatched=count_local,
                           referenceMedianDistancePx=float(np.median(dd[check])) if count_local else None,
                           primaryPeakDistancePixels=primary_dist,finiteNonzeroTargetPixels=int(stamp.sum()),
                           bothVisitMaxima=both,nearestPeakDistanceToWorseVisitArcsec=float(near[best].max()),
                           nearestPeakCoordinates=(maxima[best]+origin).tolist()))
    data=dict(schema="BKL046_GO9433_FIVE_PEAK_MOSAIC_READBACK_V1",pins=PINS,associationArcsec=RADIUS,
              records=output,classificationComplete=False,falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(data,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(json.dumps([{k:r[k] for k in ("source","filter","registrationQualified","localReferencesMatched","bothVisitMaxima",
                                        "nearestPeakDistanceToWorseVisitArcsec")} for r in output]))

if __name__=="__main__":
    main()
