"""Estimate a sky-pair effective gain on a fixed detector grid, with overscan controls."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEST=Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-Guadagno-Flat-20261207")
PLAN="61f850b84e8590910250012ac96d1f466f275dad0a242bce3fbe10eb591d7b98"
RAW="808793b4196d699a3b3b7c42fea4471fec553d07d344738090391270d8c01c0a"
DQ="a478cbda5e4f9af7ccb6062edd2633908f9af9b1469fb16c4ed3c44f78f66e1a"
NOISE="e67d78801c53a63595e07fd7bc9b5400ae970002caf8e45e98ebb6c7bdcae14f"
CELL=256
SOURCE_BITS=(1<<1)|(1<<11)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pinned input changed: {path.name}")
    return value


def store(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(value,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


def name(ref,role):
    prefix=f"ztf_{ref}_000282_zr_c08_o"
    return prefix+(".fits.fz" if role=="raw" else "_q1_mskimg.fits")


def freeze(plan,raw_api,dq_api,fits,np):
    entries=[]
    for pair in plan["pairs"]:
        for ref in pair["ref"]:
            for role in ("raw","mask"):
                filename=name(ref,role)
                partial=DEST/(filename+".partial")
                final=DEST/filename
                need(partial.exists()!=final.exists(),"Ambiguous input")
                data=(partial if partial.exists() else final).read_bytes()
                if role=="raw":
                    jd,amp,_,_=raw_api["read_quadrant"](data,ref,8,fits,np)
                else:
                    _,h=dq_api["value_mask"](data,ref,8,fits,np)
                    jd,amp=h["OBSJD"],None
                date=f"{ref[:4]}/{ref[4:8]}/{ref[8:]}/"
                category="raw" if role=="raw" else "sci"
                entries.append(dict(ref=ref,role=role,file=filename,obsjd=jd,amplifier=amp,
                                    sha256=digest(data),bytes=len(data),
                                    url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/{category}/{date}{filename}"))
    for entry in entries:
        partial=DEST/(entry["file"]+".partial")
        if partial.exists():
            read(partial,entry["sha256"])
            partial.rename(DEST/entry["file"])
    store(HERE/"inputs.json",dict(protocolSha256=PLAN,products=entries))


def image(ref,entries,loaders,fits,WCS,np):
    raw_api,dq_api,noise=loaders
    raw=entries[ref,"raw"]
    mask=entries[ref,"mask"]
    content=read(DEST/raw["file"],raw["sha256"])
    obs,amp,array,strip=raw_api["read_quadrant"](content,ref,8,fits,np)
    flag,h=dq_api["value_mask"](read(DEST/mask["file"],mask["sha256"]),ref,8,fits,np)
    need(obs==raw["obsjd"]==mask["obsjd"]==h["OBSJD"] and amp==raw["amplifier"],"Readout time or channel differs")
    image_step,read_step,gain=noise["step_and_gain"](content,fits,np)
    return dict(pixels=array.astype(float)-np.median(strip,axis=1)[:,None],good=flag==0,
                flag=flag,strip=strip.astype(float),wcs=WCS(h).celestial,obs=obs,
                gain=gain,imageQ=image_step**2/12,stripQ=read_step**2/12)


def orientation(pose,np):
    # The source-bit footprint should overlap the highest raw intensities in the registered orientation.
    box=np.s_[128:2944,128:2944]
    data=pose["pixels"][box]
    source=(pose["flag"] & SOURCE_BITS)!=0
    peak=data>=np.percentile(data,99)
    occupancies=[]
    for flags in (source,source[:,::-1],source[::-1],source[::-1,::-1]):
        occupancies.append(float(flags[box][peak].mean()))
    need(occupancies[0]>=.65 and occupancies[0]-max(occupancies[1:])>=.2,
         f"Raw mask orientation unverified: {occupancies}")
    return occupancies


def pairwise(a,b,axis,np):
    if axis=="horizontal":
        return a[:,1::2]-a[:,::2],b[:,1::2]&b[:,::2]
    return a[1::2,:]-a[::2,:],b[1::2,:]&b[::2,:]


def stats(values,scale,np):
    centered=values-np.median(values)
    sigma=float(scale*np.median(np.abs(centered)))
    return sigma**2/2,float(np.mean(np.clip(centered,-5*sigma,5*sigma)**2))/2


def report(a,b,noise,plan,np):
    orientation_validation=[orientation(pose,np) for pose in (a,b)]
    px,py=np.meshgrid(np.linspace(128,2943,9),np.linspace(128,2943,9))
    qx,qy=b["wcs"].world_to_pixel(a["wcs"].pixel_to_world(px,py))
    max_shift=float(np.max(np.hypot(qx-px,qy-py)))
    need(np.isfinite(max_shift),"Sky matching is indeterminate")
    metadata=dict(wcsMaxShiftPx=max_shift,sourceFlagPeakOccupancyIdentityFlipXFlipYFlipXY=orientation_validation,
                  nominalGainElectronsPerDn=[a["gain"],b["gain"]])
    if max_shift>plan["maximumWindowCornerMisalignmentPx"]:
        return dict(metadata,qualified=False,reason="WCS_SHIFT_EXCEEDS_GRID_BOUND")
    common=a["good"]&b["good"]
    difference=a["pixels"]-b["pixels"]
    variance_q=a["imageQ"]+b["imageQ"]
    strip_q=a["stripQ"]+b["stripQ"]
    sample=a["strip"][128:2944,5:25]-b["strip"][128:2944,5:25]
    by_axis={}
    rejects=dict(mask=0,level=0)
    cuts=[]
    for y in range(128,2944,CELL):
        for x in range(128,2944,CELL):
            cut=np.s_[y:y+CELL,x:x+CELL]
            valid=common[cut]
            if valid.mean()<plan["minimumHalfMaskedSupport"]:
                rejects["mask"]+=1
                continue
            levels=np.array([np.median(pose["pixels"][cut][valid]) for pose in (a,b)])
            if min(levels)<=0 or abs(levels[0]-levels[1])/np.mean(levels)>plan["maximumRelativeLevelChange"]:
                rejects["level"]+=1
                continue
            cuts.append((cut,valid,levels))
    if len(cuts)<20:
        return dict(metadata,qualified=False,reason="INSUFFICIENT_STABLE_SKY_CELLS",retainedCells=len(cuts),rejected=rejects)
    for axis in ("horizontal","vertical"):
        raw_overscan,_=pairwise(sample,np.ones_like(sample,dtype=bool),axis,np)
        electronic=np.array(stats(raw_overscan.ravel(),noise["MAD_SCALE"],np))-strip_q
        samples=[]
        for cut,valid,levels in cuts:
            delta,paired=pairwise(difference[cut],valid,axis,np)
            if paired.sum()<.25*(CELL**2//2):
                continue
            temporal=np.array(stats(delta[paired],noise["MAD_SCALE"],np))
            measured_photon=temporal-electronic-variance_q
            if (measured_photon>0).all():
                samples.append((levels.sum(),*measured_photon,*(levels.sum()/measured_photon)))
        need(len(samples)>=20,f"Too few finite positive {axis} estimates")
        values=np.array(samples)
        by_axis[axis]=dict(qualifiedCells=len(samples),electronicTemporalVarianceDn2=electronic.tolist(),
                           levelsSumDnP10P50P90=np.percentile(values[:,0],[10,50,90]).tolist(),
                           photonTemporalVarianceDn2P10P50P90=np.percentile(values[:,1:3],[10,50,90],axis=0).T.tolist(),
                           effectiveGainElectronsPerDnP10P50P90=np.percentile(values[:,3:5],[10,50,90],axis=0).T.tolist())
    return dict(metadata,qualified=True,rejected=rejects,orientation=by_axis,
                gainEstimators=["MAD_gaussian_equivalent","winsorized_5MAD"])


def main(plan,manifest,output,loaders,fits,WCS,np):
    contents=manifest.read_bytes()
    items=json.loads(contents)
    need(items["protocolSha256"]==PLAN,"Protocol binding differs")
    rows=items["products"]
    expected=[(ref,role) for pair in plan["pairs"] for ref in pair["ref"] for role in ("raw","mask")]
    need([(row["ref"],row["role"]) for row in rows]==expected,"Input roster differs")
    entries={(row["ref"],row["role"]):row for row in rows}
    pairs=[]
    for pair in plan["pairs"]:
        a,b=[image(ref,entries,loaders,fits,WCS,np) for ref in pair["ref"]]
        pairs.append(dict(pair,**report(a,b,loaders[2],plan,np)))
    store(output,dict(schema="BKL046_ZTF_SAME_SKY_EFFECTIVE_GAIN_V1",protocolSha256=PLAN,
                      acquisitionSha256=digest(contents),pairs=pairs,nativeExecutions=0,
                      isIndependentFlatPhotonTransfer=False,scientificClosures=0))


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    frozen=json.loads(read(HERE/"protocollo.json",PLAN))
    sources=[(BASE/"BKL046-ZTF-M20-Raw-Controlli-20261207"/"misura.py",RAW),
             (BASE/"BKL046-ZTF-Raw-Rumore-DQ-20261207"/"misura.py",DQ),
             (BASE/"BKL046-ZTF-Raw-Rumore-Controlli-20261207"/"misura.py",NOISE)]
    loaders=[]
    for path,sha in sources:
        read(path,sha)
        loaders.append(runpy.run_path(str(path)))
    if sys.argv[1:] == ["freeze"]:
        freeze(frozen,*loaders[:2],fits,np)
    else:
        main(frozen,HERE/"inputs.json",Path(sys.argv[1]),loaders,fits,WCS,np)
