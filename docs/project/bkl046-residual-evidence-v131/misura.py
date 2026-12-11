"""Measure centroid transfer across deliberately shifted WFC3 pointings."""
from collections import Counter
import csv
from hashlib import file_digest, sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import warnings

METHODS = ("peak3", "fixed5", "fixed7")


def read(path, digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return raw


def helper(path, digest, name):
    scope={"__name__":"verified_helper"}
    exec(compile(read(path,digest),str(path),"exec"),scope)
    return scope[name]


def align(np, image, err, dq, xy, radius, step=1):
    """Scan one common integer offset using only fit-group catalogue stars."""
    values=np.arange(-radius,radius+1,step)
    yy,xx=np.meshgrid(values,values,indexing="ij")
    dx,dy=xx.ravel(),yy.ravel()
    positions=np.rint(xy).astype(int)
    height,width=image.shape
    pad=radius+3
    positions=positions[((positions[:,0]>=pad)&(positions[:,0]<width-pad)&
                         (positions[:,1]>=pad)&(positions[:,1]<height-pad))]
    assert len(positions)>=25
    scores=[]
    for x,y in positions:
        sl=np.s_[y-pad:y+pad+1,x-pad:x+pad+1]
        stamp=image[sl].astype(float)
        sigma=err[sl].astype(float)
        good=(dq[sl]==0)&np.isfinite(stamp)&np.isfinite(sigma)&(sigma>0)
        if good.sum()<stamp.size//2:
            continue
        sky=np.median(stamp[good])
        total=np.zeros(len(dx))
        variance=np.zeros(len(dx))
        valid=np.ones(len(dx),dtype=bool)
        for i in (-1,0,1):
            for j in (-1,0,1):
                k,l=pad+dy+j,pad+dx+i
                total+=np.where(good[k,l],stamp[k,l]-sky,0)
                variance+=np.where(good[k,l],sigma[k,l]**2,0)
                valid&=good[k,l]
        snr=np.divide(total,np.sqrt(variance),out=np.zeros(len(dx)),where=valid)
        scores.append(np.arcsinh(np.maximum(snr,0)/5))
    assert len(scores)>=25
    objective=np.asarray(scores).mean(axis=0)
    best=int(np.argmax(objective))
    candidates=np.flatnonzero((abs(dx-dx[best])>2)|(abs(dy-dy[best])>2))
    runner=float(objective[candidates].max())
    offset=[int(dx[best]),int(dy[best])]
    assert objective[best]>runner, (radius, xy.shape, float(objective[best]),runner)
    center=int(np.flatnonzero((dx==0)&(dy==0))[0])
    return offset,dict(trainingStars=len(scores),offset=offset,score=float(objective[best]),
                       unshiftedScore=float(objective[center]),runnerOutside2Pixels=runner)


def pipeline_wcs(np,fits,WCS,file,sci,name):
    orig=[h for h in file if h.name=="HDRLET" and h.header.get("HDRNAME")==name+"_flt_IDC_2731450pi"]
    assert len(orig)==1 and not orig[0].header["COMPRESS"]
    raw=orig[0].data.tobytes()
    with fits.open(BytesIO(raw),memmap=False) as embedded:
        assert embedded[0].header["WCSNAME"]=="IDC_2731450pi"
        match=[h for h in embedded if h.name=="SIPWCS" and
               (h.header["TG_ENAME"],h.header["TG_EVER"])==("SCI",sci.ver)]
        assert len(match)==1 and match[0].header["WCSNAME"]=="IDC_2731450pi"
        wcs=WCS(match[0].header,embedded).celestial
    assert wcs.sip is not None and wcs.cpdis1 is not None and wcs.det2im1 is not None
    active=WCS(sci.header,file).celestial
    y,x=sci.shape
    xx,yy=np.meshgrid(np.linspace(50,x-51,7),np.linspace(50,y-51,7))
    lon,lat=wcs.pixel_to_world_values(xx,yy)
    rx,ry=wcs.world_to_pixel_values(lon,lat)
    assert np.max(np.hypot(rx-xx,ry-yy))<.001
    ax,ay=active.world_to_pixel_values(lon,lat)
    shift=np.hypot(ax-xx,ay-yy)
    assert np.isfinite(shift).all()
    proof=dict(baseName=orig[0].header["WCSNAME"],headerletSha256=sha256(raw).hexdigest(),
               assignedScienceExtver=sci.ver,activeName=sci.header["WCSNAME"],
               activeNMatches=sci.header.get("NMATCHES"),baseToActiveMedianPixels=float(np.median(shift)))
    return wcs,proof


def main(out, root, volume, deps, expected):
    sys.path.insert(0,str(deps))
    import astropy
    from astropy import units as u
    from astropy.coordinates import SkyCoord,get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)

    p=json.loads(read(out/"protocollo.json",expected))
    readout=json.loads(read(root/"acquisition.json",p["manifest"]))
    read(root/"acquisition-plan.json",readout["planSha256"])
    gaia_root=volume/"BKL046-WFC3-47Tuc-Gaia-centri-v1"
    peak=helper(gaia_root/"misura.py",p["peakCode"],"measurement")
    fixed=helper(volume/"BKL046-WFC3-47Tuc-finestre-fisse-v1"/"misura.py",p["fixedCode"],"center")
    table=list(csv.DictReader(StringIO(read(gaia_root/"gaia-dr3.csv",p["catalog"]).decode("utf-8-sig"))))
    ids=[r["source_id"] for r in table]
    assert len(set(ids))==len(ids)==9845

    def values(key, missing=0.):
        return np.array([float(r[key]) if r[key] else missing for r in table])

    roles=["holdout" if sha256(s.encode()).digest()[0]%2 else "training" for s in ids]
    clean=np.isfinite(values("ruwe",np.nan)) & (values("ruwe",np.nan)<=1.4)
    for key in ("pmra","pmdec","ra_error","dec_error"):
        clean &= np.isfinite(values(key,np.nan))
    peak_plan=dict(peakSearchPx=4,maximumSaturationElectrons=45000,minimumPatchSNR=20)
    fixed_plan=dict(minSkyPixels=45,minSNR=20,maxPeak=45000)
    cone=SkyCoord(*p["referenceCone"][:2],unit="deg")
    fields={}
    for receipt in readout["acquisitions"]:
        path=root/"source"/receipt["file"]
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==receipt["sha256"]
        assert path.stat().st_size==receipt["bytes"]
        with fits.open(path,memmap=False) as file:
            header=file[0].header
            name=header["ROOTNAME"].lower()
            assert receipt["file"]==name+"_flc.fits"
            assert (header["TARGNAME"],header["PROPOSID"],header["FILTER"],header["EXPTIME"],header["EXPFLAG"])==(
                   "NGC104",11444,"F606W",350.,"NORMAL")
            epoch=Time((header["EXPSTART"]+header["EXPEND"])/2,format="mjd",scale="utc")
            dt=epoch.tcb.jyear-values("ref_epoch")
            lon=np.deg2rad(values("ra")+dt*values("pmra")/3.6e6/np.cos(np.deg2rad(values("dec"))))
            lat=np.deg2rad(values("dec")+dt*values("pmdec")/3.6e6)
            vect=np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
            earth=get_body_barycentric("earth",epoch).xyz.to_value("au")
            vect-=earth[:,None]*np.deg2rad(np.maximum(0.,values("parallax"))/3.6e6)
            position=SkyCoord(x=vect[0]*u.one,y=vect[1]*u.one,z=vect[2]*u.one,
                              representation_type="cartesian",frame="icrs").spherical
            distance=vect/np.linalg.norm(vect,axis=0)
            dec=position.lat.deg
            order=np.argsort(dec,kind="stable")
            sorted_dec=dec[order]
            half=1.2/3600
            isolated=np.ones(len(ids),dtype=bool)
            for idx, dec0 in enumerate(dec):
                first,last=np.searchsorted(sorted_dec,[dec0-half,dec0+half])
                nears=order[first:last]
                nears=nears[nears!=idx]
                if len(nears):
                    chord=np.linalg.norm(distance[:,nears]-distance[:,idx,None],axis=0)
                    isolated[idx]=not (chord<2*np.sin(np.deg2rad(half)/2)).any()
            for sci in (h for h in file if h.name=="SCI"):
                chip=int(sci.header["CCDCHIP"])
                assert sci.header["BUNIT"]=="ELECTRONS" and (name,chip) not in fields
                wcs,geometry=pipeline_wcs(np,fits,WCS,file,sci,name)
                height,width=sci.shape
                edge=np.linspace(0,1,50)
                xs=np.concatenate([edge,edge,edge*0,edge*0+1])*(width-1)
                ys=np.concatenate([edge*0,edge*0+1,edge,edge])*(height-1)
                footprint=float(cone.separation(wcs.pixel_to_world(xs,ys)).deg.max())
                assert footprint+.001 < p["referenceCone"][2],(name,chip,footprint)
                candidates=np.array(wcs.world_to_pixel_values(position.lon.deg,position.lat.deg)).T
                inside=(candidates[:,0]>=0)&(candidates[:,0]<width)&(candidates[:,1]>=0)&(candidates[:,1]<height)
                rows={}
                sci_data,err,dq=sci.data,file["ERR",sci.ver].data,file["DQ",sci.ver].data
                training_mask=inside&clean&isolated&np.asarray([r=="training" for r in roles])
                first_offset,first=align(np,sci_data,err,dq,candidates[training_mask],p["wideRadius"], p["wideStep"])
                assert max(map(abs,first_offset))<p["wideRadius"],(name,chip,first_offset)
                correction,coarse=align(np,sci_data,err,dq,candidates[training_mask]+first_offset,p["fineRadius"])
                if max(map(abs,correction))>=p["fineRadius"]:
                    initial_fine=coarse
                    correction,coarse=align(np,sci_data,err,dq,candidates[training_mask]+first_offset,p["expandedFineRadius"])
                    coarse["initialFine"]=initial_fine
                    assert max(map(abs,correction))<p["expandedFineRadius"],(name,chip,correction)
                offset=(np.array(first_offset)+correction).tolist()
                coarse["wideScan"]=first
                coarse["fineCorrection"]=correction
                coarse["offset"]=offset
                coarse["role"]="training"
                for idx in np.where(inside)[0]:
                    xy=candidates[idx]
                    row=dict(role=roles[idx],projection=xy.tolist(),verdicts={},center={})
                    rows[ids[idx]]=row
                    if not clean[idx] or not isolated[idx]:
                        flag="GAIA_QUALITY" if not clean[idx] else "CATALOG_NEIGHBOR"
                        row["verdicts"]={method:flag for method in METHODS}
                        continue
                    shifted_xy=xy+offset
                    flag, found=peak(np,sci_data,err,dq,*shifted_xy,peak_plan)
                    row["verdicts"]["peak3"]=flag
                    if found:
                        row["center"]["peak3"]=found["center"]
                        row["peak"]=found["peak"]
                    for method,radius in (("fixed5",2),("fixed7",3)):
                        flag, point=fixed(np,sci_data,err,dq,shifted_xy,radius,fixed_plan)
                        row["verdicts"][method]=flag
                        if point:
                            row["center"][method]=point
                peaks=Counter(tuple(r["peak"]) for r in rows.values() if "peak" in r)
                for row in rows.values():
                    if "peak" in row and peaks[tuple(row["peak"])]>1:
                        del row["center"]["peak3"]
                        row["verdicts"]["peak3"]="DUPLICATE_PEAK"
                training=[r for r in rows.values() if r["role"]=="training" and len(r["center"])==3]
                assert len(training)>=8
                offsets={method:np.median([np.array(r["center"][method])-r["projection"] for r in training],axis=0)
                         for method in METHODS}
                fields[name,chip]=dict(wcs=wcs,rows=rows,training=len(training),offsets=offsets,footprint=footprint,coarse=coarse,geometry=geometry)

    expect=len(readout["acquisitions"])*2
    assert len(fields)==expect==8
    def stats(d):
        d=np.asarray(d)
        return dict(median=float(np.median(d)),p90=float(np.quantile(d,.9)),aboveQuarter=int((d>.25).sum()))

    comparisons=[]
    for (exposure,chip), current in sorted(fields.items()):
        if exposure==p["anchor"]:
            continue
        anchor=fields[p["anchor"],chip]
        a,b=anchor["rows"],current["rows"]
        intersection=sorted(s for s in set(a)&set(b) if a[s]["role"]==b[s]["role"]=="holdout")
        selected=[s for s in intersection if len(a[s]["center"])==len(b[s]["center"])==3]
        a_wcs,b_wcs=anchor["wcs"],current["wcs"]

        def to_anchor(xy):
            return np.array(a_wcs.world_to_pixel_values(*b_wcs.pixel_to_world_values(*xy.T))).T

        native_a=np.array([a[s]["projection"] for s in selected])
        native_b=np.array([b[s]["projection"] for s in selected])
        shift=np.linalg.norm(native_b-native_a,axis=1)
        result=dict(exposure=exposure,chip=chip,holdoutOverlap=len(intersection),paired=len(selected),
                    training=[anchor["training"],current["training"]],
                    detectorShift=dict(min=float(min(shift)),median=float(np.median(shift)),max=float(max(shift))) if len(shift) else None,
                    measures={},rows=[])
        for s in intersection:
            row=dict(sourceId=s,anchorState=a[s]["verdicts"],targetState=b[s]["verdicts"])
            result["rows"].append(row)
        if len(selected)<p["minimumCommonPairs"]:
            result["state"]="INSUFFICIENT_COMMON_PAIRS"
            comparisons.append(result)
            continue
        if min(shift)<=p["minimumDetectorShiftPixels"]:
            result["state"]="INSUFFICIENT_SHIFT"
            comparisons.append(result)
            continue
        result["state"]="EVALUATED"
        admitted=set(selected)
        retained={r["sourceId"]:r for r in result["rows"] if r["sourceId"] in admitted}
        for method in METHODS:
            ax=np.array([a[s]["center"][method] for s in selected])
            bx=np.array([b[s]["center"][method] for s in selected])
            raw=np.linalg.norm(to_anchor(bx)-ax,axis=1)
            corrected=np.linalg.norm(to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method]),axis=1)
            result["measures"][method]=dict(raw=stats(raw),translation=stats(corrected))
            for sid,v,w in zip(selected,raw,corrected,strict=True):
                retained[sid].setdefault("distances",{})[method]=[float(v),float(w)]
        comparisons.append(result)
    assert len(comparisons)==6
    projected=[dict(exposure=name,chip=chip,training=cell["training"],coneFootprintDegrees=cell["footprint"],coarse=cell["coarse"],geometry=cell["geometry"],
                   counts={k:dict(Counter(r["verdicts"][k] for r in cell["rows"].values())) for k in METHODS})
               for (name,chip),cell in sorted(fields.items())]
    report=dict(schema=p["schema"],protocolSha256=expected,projected=projected,comparisons=comparisons,
                independentVisit=False,absoluteTruth=False,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (out/"riepilogo.json").open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
