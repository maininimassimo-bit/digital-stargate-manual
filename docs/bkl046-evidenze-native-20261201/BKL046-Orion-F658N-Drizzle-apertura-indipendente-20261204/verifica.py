from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

REFERENCE_CODE="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
ENGINE={
    "resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
    "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73",
}
PAM={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
     2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
ROLES=("j8mf01esq","j8mf01euq","j8oc01svq","j8oc01sxq")
CONFIG=[(s,p,f) for s in (.05,.025) for p in (.7,1.) for f in (0.,.5)]
RADII=(.10,.25)


class Rejected(Exception):
    pass


def pinned(path,wanted):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=wanted:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def arrays(hd,version,index,np):
    data=[]
    for name in ("SCI","ERR","DQ"):
        hdu=hd[name,version]
        dtype=np.int64 if name=="DQ" else np.float64
        data.append(np.asarray(hdu.section[index],dtype=dtype)*hdu.header.get("BSCALE",1)+hdu.header.get("BZERO",0))
    return data


def candidates(hd,version,np,filters):
    science,sigma,dq=arrays(hd,version,np.s_[:,:],np)
    valid=(dq==0)&np.isfinite(science)&np.isfinite(sigma)&(sigma>0)
    # A local symmetric baseline removes large-scale nebular structure before peak selection.
    values=np.where(valid,science,0)
    count=filters.uniform_filter(valid.astype(np.float64),size=9)
    background=filters.uniform_filter(values,size=9)/np.maximum(count,.01)
    score=np.where(valid&(count>.9),(science-background)/np.where(valid,sigma,1),-np.inf)
    peaks=(score==filters.maximum_filter(score,size=9))&(score>=12)
    out=[]
    for y0 in range(32,science.shape[0]-32,500):
        for x0 in range(32,science.shape[1]-32,500):
            tile=peaks[y0:min(y0+500,science.shape[0]-32),x0:min(x0+500,science.shape[1]-32)]
            coordinates=[(int(y+y0),int(x+x0)) for y,x in zip(*np.where(tile),strict=True)]
            rank=sorted(coordinates,key=lambda pos:(-score[pos],pos))
            selected=[]
            for y,x in rank:
                if any((y-v)**2+(x-u)**2<32**2 for u,v in selected+out):
                    continue
                section=np.s_[y-1:y+2,x-1:x+2]
                if not valid[section].all() or np.sum((science[section]-background[y,x])>2*sigma[section])<4:
                    continue
                selected.append((x,y))
                if len(selected)==2:
                    break
            out.extend(selected)
    return out


def locate(wcss,position):
    matches=[]
    for version,wcs in wcss.items():
        try:
            x,y=wcs.world_to_pixel(position)
        except Exception as error:
            if error.__class__.__name__!="NoConvergence":
                raise
            continue
        if not (32<=x<4064 and 32<=y<2016):
            continue
        matches.append((version,float(x),float(y)))
    if len(matches)!=1:
        raise Rejected("NO_UNAMBIGUOUS_CHIP")
    return matches[0]


def stamp(hd,version,wcs,x,y,pam,np):
    xx,yy=round(x),round(y)
    index=np.s_[yy-16:yy+17,xx-16:xx+17]
    data,sigma,dq=arrays(hd,version,index,np)
    gy,gx=np.mgrid[yy-16:yy+17,xx-16:xx+17]
    valid=(dq==0)&np.isfinite(data)&np.isfinite(sigma)&(sigma>0)
    distance=np.hypot(gx-x,gy-y)
    if np.any((dq[distance<=5].astype(np.int64)&(256|2048))!=0):
        raise Rejected("SATURATION_BITS")
    sky=valid&(distance>=9)&(distance<=13)
    if sky.sum()<60:
        raise Rejected("CENTER_BACKGROUND_DQ")
    baseline=np.median(data[sky])
    core=valid&(distance<=2.4)
    if core.sum()<8:
        raise Rejected("CENTER_DQ")
    weight=np.where(core,np.maximum(data-baseline,0),0)
    total=weight.sum()
    if total<=0 or np.max(np.where(core,(data-baseline)/np.where(valid,sigma,1),-np.inf))<8:
        raise Rejected("NO_SIGNIFICANT_MATCH")
    cx=float((gx*weight).sum()/total)
    cy=float((gy*weight).sum()/total)
    if np.hypot(cx-x,cy-y)>1.7:
        raise Rejected("CENTER_MISMATCH")
    center=wcs.pixel_to_world(cx,cy)
    ex,ny=center.spherical_offsets_to(wcs.pixel_to_world(gx,gy))
    sx,sy=ex.arcsec,ny.arcsec
    dist=np.hypot(sx,sy)
    annulus=valid&(dist>=.45)&(dist<=.65)
    basis=np.stack([np.ones_like(sx),sx,sy],axis=-1)
    fit,_,rank,_=np.linalg.lstsq(basis[annulus],data[annulus],rcond=None)
    if annulus.sum()<30 or rank!=3:
        raise Rejected("PHOTOMETRY_BACKGROUND_DQ")
    sci=hd["SCI",version]
    return dict(center=center,data=np.where(valid,data,0),net=np.where(valid,data-basis@fit,0).astype("float32"),
                valid=valid,points=np.stack([sx,sy],axis=-1),pam=np.array(pam.section[index]),
                sigma=np.where(valid,sigma,0),basis=basis,annulus=annulus,
                exposure=float(hd[0].header["EXPTIME"]),photflam=float(sci.header["PHOTFLAM"]),
                chip=sci.header["CCDCHIP"])


def measure(frame,geom,integrate,coadd,grids,np):
    points=frame["points"]
    input_geo=geom(points,np.gradient(points,axis=1),np.gradient(points,axis=0))
    detector=[]
    detector_err=[]
    for radius in RADII:
        use,fraction=input_geo[radius,48]
        if not frame["valid"][use][fraction>0].all():
            raise Rejected("INPUT_APERTURE_DQ")
        coeff=np.zeros(frame["valid"].shape)
        coeff[use]=fraction*frame["pam"][use]/frame["exposure"]
        c=coeff.ravel()
        basis=frame["basis"].reshape(-1,3)
        annulus=frame["annulus"].ravel()
        c[annulus]-=(c@basis)@np.linalg.pinv(basis[annulus])
        detector.append(float(c@frame["data"].ravel()))
        detector_err.append(float(np.linalg.norm(c*frame["sigma"].ravel())))
    if min(detector)<=0 or min(detector_err)<=0 or detector[1]/detector_err[1]<20:
        raise Rejected("APERTURE_SNR_UNDER_20")
    rate_map=dict(science=frame["net"],weights=frame["valid"].astype("float32"),
                  exposure=frame["exposure"],sky=points)
    changes=[]
    for scale,pixfrac,phase in CONFIG:
        image,weight=coadd([rate_map],scale,pixfrac,"gaia",phase)
        good=(weight>0)&np.isfinite(image)
        area=np.full(image.shape,scale**2)
        values=[integrate(image,good,area,grids[scale,phase][r,48]) for r in RADII]
        changes.append([100*(v/x-1) if v is not None else None for v,x in zip(values,detector,strict=True)])
    return dict(chip=frame["chip"],detectorRate=detector,detectorFormalSnr=[x/y for x,y in zip(detector,detector_err,strict=True)],
                normalizedDetectorFlux025=detector[1]*frame["photflam"],changePercent=changes)


def pair(entries,roles):
    if any("detectorRate" not in entries[r] for r in roles):
        return "DETECTOR_SUPPORT_OR_SNR",None
    a,b=(entries[r]["normalizedDetectorFlux025"] for r in roles)
    repeat=200*(b-a)/(a+b)
    if abs(repeat)>10:
        return "DETECTOR_WITHIN_PAIR_DISAGREEMENT",repeat
    return "ELIGIBLE",repeat


def main():
    archive,assets,out,runtime,drizzle,scipy,manifest_pin=map(str,sys.argv[1:])
    archive,assets,out,runtime,drizzle,scipy=map(Path,(archive,assets,out,runtime,drizzle,scipy))
    for f,h in ENGINE.items():
        pinned(drizzle/"drizzle"/f,h)
    sys.path[:0]=[str(runtime),str(drizzle),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS, FITSFixedWarning
    from scipy import ndimage
    scope=dict(np=np,output_x=np.mgrid[-27:28,-27:28][1],radii=RADII,
               output_y=np.mgrid[-27:28,-27:28][0],subdivisions=(48,),nominal_area=.05**2)
    from drizzle.resample import Drizzle
    scope["Drizzle"]=Drizzle
    import ast
    import textwrap
    source=pinned(archive/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"/"verifica.py",
                  REFERENCE_CODE).read_text(encoding="utf-8")
    main_function=next(node for node in ast.parse(source).body
                       if isinstance(node,ast.FunctionDef) and node.name=="main")
    lines=source.splitlines(keepends=True)
    for node in main_function.body:
        if isinstance(node,ast.FunctionDef) and node.name in ("coadd","geometry","integrate"):
            block=textwrap.dedent("".join(lines[node.lineno-1:node.end_lineno]))
            exec(compile(block,"<pinned-n11b>", "exec"),scope)
    geom,integrate,coadd=(scope[key] for key in ("geometry","integrate","coadd"))
    grids={}
    for s,_,p in CONFIG:
        if (s,p) not in grids:
            xy=np.stack([(scope["output_x"]-p)*s,(scope["output_y"]-p)*s],axis=-1)
            grids[s,p]=geom(xy,np.broadcast_to([s,0],xy.shape),np.broadcast_to([0,s],xy.shape))
    manifest=json.loads(pinned(assets/"ingressi.json",manifest_pin).read_bytes())
    if tuple(x["root"] for x in manifest["files"])!=ROLES:
        raise ValueError("Frozen cohort differs")
    rows=[]
    with ExitStack() as stack,warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        pams={c:stack.enter_context(fits.open(pinned(
            archive/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/f"wfc{c}_newpam.fits",pin),memmap=True))[0]
              for c,pin in PAM.items()}
        hds={}
        wcss={}
        for spec in manifest["files"]:
            root=spec["root"]
            path=pinned(assets/spec["file"],spec["sha256"])
            if path.stat().st_size!=spec["bytes"]:
                raise ValueError("FLC size differs")
            hd=stack.enter_context(fits.open(path,memmap=True,do_not_scale_image_data=True))
            header=hd[0].header
            if (header["INSTRUME"],header["DETECTOR"],header["FILTER1"],header["EXPTIME"])!=(
                "ACS","WFC","F658N",spec["expTime"]):
                raise ValueError("FLC observing mode differs")
            for version in (1,2):
                sci=hd["SCI",version]
                h=sci.header
                if sci.shape!=(2048,4096) or hd["ERR",version].shape!=sci.shape or (
                    h["LTV1"],h["LTV2"],h["LTM1_1"],h["LTM2_2"],h["BUNIT"])!=(0.,0.,1.,1.,"ELECTRONS"):
                    raise ValueError("FLC detector mapping differs")
            hds[root]=hd
            wcss[root]={i:WCS(hd["SCI",i].header,hd).celestial for i in (1,2)}
        primary=ROLES[0]
        for version in (1,2):
            origin_wcs=wcss[primary][version]
            for x,y in candidates(hds[primary],version,np,ndimage):
                point=origin_wcs.pixel_to_world(x,y)
                entries={}
                for root in ROLES:
                    try:
                        if root==primary:
                            v,px,py=version,x,y
                        else:
                            v,px,py=locate(wcss[root],point)
                        hd=hds[root]
                        frame=stamp(hd,v,wcss[root][v],px,py,pams[hd["SCI",v].header["CCDCHIP"]],np)
                        entries[root]=measure(frame,geom,integrate,coadd,grids,np)
                        entries[root]["offsetArcsec"]=float(frame["center"].separation(point).arcsec)
                        if root==primary:
                            point=frame["center"]
                    except Rejected as error:
                        entries[root]=dict(exclusion=str(error))
                short,short_repeat=pair(entries,ROLES[:2])
                long,long_repeat=pair(entries,ROLES[2:])
                rows.append(dict(anchorExtension=version,x=x,y=y,
                                 skyIcrs=[float(point.ra.deg),float(point.dec.deg)],shortStatus=short,
                                 longStatus=long,shortPairDeltaPercent=short_repeat,longPairDeltaPercent=long_repeat,
                                 exposures=entries))
    report=dict(schema="BKL046_ORION_ACS_F658N_INDEPENDENT_APERTURE_V1",roots=ROLES,configs=CONFIG,radii=RADII,
                sourceSelection="first short exposure only, spatial strata, two significant separated supported peaks per tile",
                thresholdPairSymmetricDetectorFluxPercent=10,manifestSha256=manifest_pin,rows=rows,
                scientificClosures=0,nativeExecutions=0)
    with (out/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

