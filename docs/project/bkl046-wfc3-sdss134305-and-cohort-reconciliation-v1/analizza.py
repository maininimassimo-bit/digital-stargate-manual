from collections import Counter
from hashlib import file_digest
from itertools import combinations
import csv,io,json,math,sys,warnings
from pathlib import Path
from runpy import run_path
from statistics import median

PINS={
  "gaiaCatalog":"5f14cfe9177033b5738ef975af8b6a40605fdaed883e062d1528a7b8b2c4baf0",
  "gaiaReceipt":"e33d0a3176f3bf695c308471138627f9232c8f5920c4ae2e62673f974aff896f",
  "acquisition":"fcb993e0bfbe28e8c1d16178cc9ac86717a8e5bc0a254ad903dc02187d79f688",
  "cohortCode":"28edbe42674e436266e3927324fdebcd4e069491e255d10fea3a2587d63d709c",
  "cohortProtocol":"3e7df34612344d0c3b851191724b6d258c1c99c319b635c1c5e50af9477175e9",
  "priorAnnulus":"6616dec484bc5665c2dddafde23e96ed179d67a005b45e7d8a5f4c0566ba7b7b",
  "skyHelper":"9ac931e6b84045db62f9f9d320161e49e06544f7a8c3e2d9e351208eed476c98",
  "skyRule":"0ac7c1984b73874028672a7b83d99e8a0b58960fa53cdb54b411615099d3074a",
}
BANDS=("F438W","F606W","F814W")

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def pin(path,name):
    if sha(path)!=PINS[name]:
        raise ValueError(f"Input changed: {path.name}")
    return path

def freeze(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path.name}")
        return
    with path.open("xb") as f:
        f.write(raw)

def load(path,row,pam,fits,WCS):
    if sha(path)!=row["sha256"] or path.stat().st_size!=row["bytes"]:
        raise ValueError(f"Input changed: {path.name}")
    with fits.open(path,memmap=False) as f:
        h=f[0].header
        if (h["ROOTNAME"].lower()+"_flc.fits",h["PROPOSID"],h["TARGNAME"],h["FILTER"],h["EXPTIME"],
            h["SCAN_TYP"],h["EXPFLAG"],h["PCTECORR"],h["FLUXCORR"]) != (
                row["file"],15355,"SDSSJ134305.302+270623.97",row["band"],row["exposureSeconds"],"N","NORMAL","COMPLETE","COMPLETE"):
            raise ValueError(f"FITS metadata changed: {path.name}")
        sci,=[i for i in f if i.name=="SCI" and i.header["CCDCHIP"]==2]
        err,dq=(f[k,sci.header["EXTVER"]] for k in ("ERR","DQ"))
        if sci.header["CCDCHIP"]!=2 or sci.header["BUNIT"]!="ELECTRONS" or sci.shape!=err.shape or sci.shape!=dq.shape:
            raise ValueError(f"SCI data metadata changed: {path.name}")
        x,y=(abs(float(sci.header[k])) for k in ("LTV1","LTV2"))
        if not x.is_integer() or not y.is_integer():
            raise ValueError(f"Fractional PAM address: {path.name}")
        x,y=int(x),int(y)
        sy,sx=sci.shape
        view=pam[y:y+sy,x:x+sx]
        if view.shape!=sci.shape:
            raise ValueError(f"PAM coverage mismatch: {path.name}")
        return float(h["EXPSTART"]),(sci.data,err.data,dq.data,WCS(sci.header,f).celestial,view)

def cover(np,coords,shape,margin):
    sy,sx=shape
    return (np.isfinite(coords).all(axis=1)&(coords[:,0]>=margin)&(coords[:,1]>=margin)&
            (coords[:,0]<sx-margin)&(coords[:,1]<sy-margin))

def main():
    root,assoc,cohort,prior,repeat,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime pin differs")
    acquisition=json.loads(pin(assoc/"acquisizione.json","acquisition").read_bytes())
    settings=json.loads(pin(cohort/"protocollo.json","cohortProtocol").read_bytes())
    source=run_path(str(pin(cohort/"misura.py","cohortCode")))
    previous=run_path(str(pin(prior/"analizza.py","priorAnnulus")))
    sky=run_path(str(pin(repeat/"analizza.py","skyHelper")))
    rule=json.loads(pin(repeat/"protocollo.json","skyRule").read_bytes())
    ppath=cohort/"UVIS2wfc3_map.fits"
    if sha(ppath)!=settings["pam"]["2"]:
        raise ValueError("PAM pin differs")
    pam=fits.getdata(ppath)
    rows=acquisition["records"]
    frames={row["file"]:load(assoc/"source"/row["file"],row,pam,fits,WCS) for row in rows}
    by_band={band:sorted((row["file"] for row in rows if row["band"]==band),
                         key=lambda name:(frames[name][0],name)) for band in BANDS}
    if any(len(files)!=3 for files in by_band.values()):
        raise ValueError("Expected three poses per band")
    span=max(x[0] for x in frames.values())-min(x[0] for x in frames.values())
    if span>.16:
        raise ValueError("Time span differs")
    f606=by_band["F606W"][0]
    anchor=frames[f606][1]
    step=8
    pad=settings["edgeMargin"]
    sy,sx=anchor[0].shape
    yy,xx=np.mgrid[pad:sy-pad:step,pad:sx-pad:step]
    grid=np.stack([xx.ravel(),yy.ravel()],axis=1)
    def project(points):
        world=np.stack(anchor[3].pixel_to_world_values(*points.T),axis=1)
        return {n:sky["coords_in"](np,frame,world) for n,(_,frame) in frames.items()}
    def common(points):
        coords=project(points)
        support=np.logical_and.reduce([cover(np,coords[n],frame[0].shape,pad)
                                      for n,(_,frame) in frames.items()])
        return coords,support
    grid_predictions,area=common(grid)
    band_areas={}
    for band,files in by_band.items():
        band_areas[band]=int(np.logical_and.reduce([cover(np,grid_predictions[n],frames[n][1][0].shape,pad)
                                                   for n in files]).sum())
    spec=dict(schema="BKL046_WFC3_SDSS134305_GAIA_ANNULUS_V1",pins=PINS,physicalChip=2,footprintGridPx=step,edgeMargin=pad,
              anchor=f606,observationGroups=by_band,timeLimitDays=.16,
              centers="Gaia DR3 positions projected per exposure with catalog proper motion. Frozen strict photometry." , astrometry="Barycentric linear proper motion, without annual parallax or field refitting.",
              comparison="Two comparisons relative to the earliest exposure per band. Diagnostic cap for repeat absence only.")
    freeze(root/"protocollo.json",spec)
    receipt=json.loads(pin(root/"gaia-custodia.json","gaiaReceipt").read_bytes())
    raw=pin(root/"gaia.csv","gaiaCatalog").read_bytes()
    if receipt["responseSha256"]!=PINS["gaiaCatalog"] or sha(root/"gaia.adql")!=receipt["querySha256"]:
        raise ValueError("Gaia capture receipt differs")
    catalog=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if len(catalog)!=receipt["rows"]:
        raise ValueError("Gaia catalog count differs")
    ra,dec,ref,pmra,pmdec=np.array([[float(r[k]) for k in ("ra","dec","ref_epoch","pmra","pmdec")]
                                  for r in catalog],dtype=float).reshape(-1,5).T
    predictions={}
    for name,(start,frame) in frames.items():
        dt=Time(start,format="mjd",scale="utc").jyear-ref
        correction=dt/3600000
        coords=np.stack([ra+pmra*correction/np.cos(np.deg2rad(dec)),dec+pmdec*correction],axis=1)
        predictions[name]=sky["coords_in"](np,frame,coords)
    support=np.logical_and.reduce([cover(np,predictions[n],frame[0].shape,pad)
                                  for n,(_,frame) in frames.items()])
    reasons=Counter()
    per_frame={n:Counter() for n in frames}
    successful={n:set() for n in frames}
    cohort_out=[]
    annulus_counts=Counter()
    shifted_counts=Counter()
    color_counts=Counter()
    diffs=[]
    eligibility_rows=[]
    for i in np.flatnonzero(support):
        measures={}
        statuses={}
        for name,(_,frame) in frames.items():
            value,status=source["measure"](np,frame[0],frame[1],frame[2],frame[4],predictions[name][i],settings)
            per_frame[name][status]+=1
            statuses[name]=status
            if value is not None:
                measures[name]=value
        reasons[f"passes_{len(measures)}_of_9"]+=1
        eligibility_rows.append(dict(source=catalog[i]["source_id"],byExposure=statuses))
        if len(measures)!=9:
            continue
        if any(tuple(v["peak"]) in successful[n] for n,v in measures.items()):
            reasons["duplicate"]+=1
            continue
        for n,m in measures.items():
            successful[n].add(tuple(m["peak"]))
        aperture={}
        offsets=np.asarray(sky["SKY"])
        for n,m in measures.items():
            band=next(b for b,files in by_band.items() if n in files)
            peers=[frames[k][1] for k in by_band[band] if k!=n]
            frame=frames[n][1]
            x,y=m["peak"]
            cx,cy=m["centroid"]
            dy,dx=np.mgrid[-23:24,-23:24]
            xs,ys=x+dx,y+dy
            r2=(xs-cx)**2+(ys-cy)**2
            sci=frame[0][ys,xs]*frame[4][ys,xs]
            valid=(frame[2][ys,xs]==0)&np.isfinite(sci)&np.isfinite(frame[1][ys,xs])&(frame[1][ys,xs]>0)
            bg=float(np.median(sci[valid&(r2>=settings["skyAnnulus"][0]**2)&(r2<=settings["skyAnnulus"][1]**2)]))
            ring=valid&(r2>25)&(r2<=100)
            brightest=sorted(((float(v-bg),int(a),int(b)) for v,a,b in zip(sci[ring],xs[ring],ys[ring],strict=True)),
                             key=lambda v:(-v[0],v[2],v[1]))[:4]
            peak_rows=[]
            removed=0
            for value,xx,yy in brightest[:3]:
                labels=previous["classify_pixel"](np,xx,yy,frame,peers,sky,rule,offsets)
                annulus_counts[labels["classification"]]+=1
                shifted_counts[labels["shifted"]]+=1
                if labels["classification"]=="neither_with_support":
                    removed+=value-brightest[3][0]
                peak_rows.append(dict(x=xx,y=yy,apertureNet=value,**labels))
            f5,f10=(m["electrons"][str(r)] for r in (5,10))
            if f10<=removed:
                raise ValueError("Invalid retained aperture signal")
            aperture[n]=dict(original=2500*math.log10(f10/f5),conditional=2500*math.log10((f10-removed)/f5),
                             peak=m["peak"],annulusPixels=peak_rows)
        comparisons=[]
        for epoch in (1,2):
            for a,b in combinations(BANDS,2):
                orig,cond=(aperture[by_band[b][epoch]][k]-aperture[by_band[b][0]][k]-
                           aperture[by_band[a][epoch]][k]+aperture[by_band[a][0]][k] for k in ("original","conditional"))
                diffs.append((abs(orig),abs(cond)))
                color_counts["originalAtLeast100"]+=int(abs(orig)>=100)
                color_counts["loweredBelow100"]+=int(abs(orig)>=100>abs(cond))
                color_counts["raisedTo100"]+=int(abs(orig)<100<=abs(cond))
                comparisons.append(dict(epoch=epoch,color=f"{a}-{b}",originalMmag=orig,conditionalMmag=cond))
        cohort_out.append(dict(source=catalog[i]["source_id"],frames=aperture,comparisons=comparisons))
    result=dict(protocolSha256=sha(root/"protocollo.json"),footprintGridCount=len(grid),commonFootprintGridCount=int(area.sum()),bandFootprintGridCounts=band_areas,
                catalogSources=len(catalog),catalogInCommonFootprint=int(support.sum()),strictSources=len(cohort_out),
                eligibility=reasons,byExposure=per_frame,annulusLabels=annulus_counts,shiftedControl=shifted_counts,thresholdCounts=color_counts,
                medianAbsoluteMmag=[median(row[i] for row in diffs) for i in (0,1)] if diffs else None,
                temporalSpanDays=span,stars=cohort_out,eligibilityRows=eligibility_rows,scientificClosures=0)
    freeze(out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("stars","byExposure","eligibilityRows")},sort_keys=True),flush=True)
if __name__=="__main__":
    main()
