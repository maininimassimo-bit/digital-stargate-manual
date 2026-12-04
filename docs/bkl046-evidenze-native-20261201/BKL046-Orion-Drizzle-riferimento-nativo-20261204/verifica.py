from ast import FunctionDef, parse
from contextlib import ExitStack
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import struct
import sys
import textwrap
import warnings
import zipfile

ORION_CODE="b6d860893b40798b3c7df6f3f221aaab77a42a112c4902e94f5bc538eb94bcda"
ORION_RESULT="a27d6cd514df7d2719c82c51b538bb957d839467a1deaffa1340fca6d9fc5ccf"
ORION_INPUT="6075638070aa9459e4ad8d7e12c59a6c071d78cd49c693638631b28cca774602"
BASE_CODE="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
ENGINE={"resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
        "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73"}
PAM={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
     2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
CASES=[(0.10,1.),(0.25,.7)]
CONFIG=[(r,p,s,f) for r,p in CASES for s in (.05,.025) for f in (0.,.5)]


def checked(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def norm_origin(cx,cy,np):
    return np.array([cx,cy],dtype=np.float64)


def xsf(data,np):
    if data.shape!=(33,33) or not np.isfinite(data).all() or np.min(data)<0 or np.max(data)>1:
        raise ValueError("Invalid fixture image samples")
    xml=('<?xml version="1.0" encoding="UTF-8"?><xisf version="1.0" xmlns="http://www.pixinsight.com/xisf">'
         '<Image geometry="33:33:1" sampleFormat="Float32" colorSpace="Gray" bounds="0:1" '
         'location="attachment:4096:4356"/></xisf>').encode()
    return (b"XISF0100"+struct.pack("<II",len(xml),0)+xml).ljust(4096,b"\0")+data.astype("<f4").tobytes()


def affine_fit(sky,np):
    yy,xx=np.mgrid[-16:17,-16:17]
    basis=np.stack([xx,yy,np.ones_like(xx)],axis=-1)
    fit_domain=np.linalg.norm(sky,axis=-1)<=.42
    fit,_,rank,_=np.linalg.lstsq(basis[fit_domain],sky[fit_domain],rcond=None)
    if rank!=3 or abs(np.linalg.det(fit[:2,:]))<.001:
        raise ValueError("Inadequate affine model")
    map_sky=basis@fit
    inside=np.linalg.norm(sky,axis=-1)<=.36
    residual=np.linalg.norm((map_sky-sky)[inside],axis=-1)
    matrix=np.eye(3)
    matrix[:2,:2]=fit[:2,:].T/.05
    matrix[:2,2]=fit[2,:]/.05+norm_origin(16,16,np)-matrix[:2,:2]@norm_origin(16,16,np)
    return map_sky,matrix,float(np.max(residual))


def main():
    archive,out,runtime,engine=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(engine)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    for name,pin in ENGINE.items():
        checked(engine/"drizzle"/name,pin)
    from drizzle.resample import Drizzle
    folder=archive/"BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204"
    orion=runpy.run_path(str(checked(folder/"verifica.py",ORION_CODE)))
    prior=json.loads(checked(folder/"riscontro.json",ORION_RESULT).read_bytes())
    inputs=json.loads(checked(folder/"ingressi.json",ORION_INPUT).read_bytes())
    if tuple(x["root"] for x in inputs["files"])!=orion["ROLES"] or prior["manifestSha256"]!=ORION_INPUT:
        raise ValueError("Frozen cohort differs")
    controls=archive/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
    raw=checked(controls/"verifica.py",BASE_CODE).read_text(encoding="utf-8")
    main_fun=next(node for node in parse(raw).body if isinstance(node,FunctionDef) and node.name=="main")
    output_y,output_x=np.mgrid[-27:28,-27:28]
    scope=dict(np=np,Drizzle=Drizzle,output_x=output_x,output_y=output_y,radii=(.10,.25),
               subdivisions=(48,),nominal_area=.05**2)
    for node in main_fun.body:
        if isinstance(node,FunctionDef) and node.name in ("coadd","geometry","integrate"):
            code=textwrap.dedent("".join(raw.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
            exec(compile(code,"<fixed offline geometry>","exec"),scope)
    coadd,geometry,integrate=(scope[k] for k in ("coadd","geometry","integrate"))
    grids={}
    for _,_,s,f in CONFIG:
        if (s,f) not in grids:
            xy=np.stack([(output_x-f)*s,(output_y-f)*s],axis=-1)
            grids[s,f]=geometry(xy,np.broadcast_to([s,0],xy.shape),np.broadcast_to([0,s],xy.shape))
    rows=[]
    blobs={}
    with ExitStack() as stack,warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        pams={c:stack.enter_context(fits.open(checked(
            archive/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/f"wfc{c}_newpam.fits",pin),memmap=True))[0]
              for c,pin in PAM.items()}
        hds={}
        wcss={}
        for spec in inputs["files"]:
            root=spec["root"]
            hd=stack.enter_context(fits.open(checked(folder/spec["file"],spec["sha256"]),
                                              memmap=True,do_not_scale_image_data=True))
            hds[root]=hd
            wcss[root]={v:WCS(hd["SCI",v].header,hd).celestial for v in (1,2)}
        primary=prior["roots"][0]
        for row in prior["rows"]:
            roles=[name for i,scenario in enumerate(("short","long")) if row[scenario+"Status"]=="ELIGIBLE"
                   for name in prior["roots"][2*i:2*i+2]]
            if not roles:
                continue
            v,x,y=row["anchorExtension"],row["x"],row["y"]
            primary_wcs=wcss[primary][v]
            anchor=primary_wcs.pixel_to_world(x,y)
            if "detectorRate" in row["exposures"][primary]:
                hd=hds[primary]
                anchor=orion["stamp"](hd,v,primary_wcs,x,y,pams[hd["SCI",v].header["CCDCHIP"]],np)["center"]
            np.testing.assert_allclose([anchor.ra.deg,anchor.dec.deg],row["skyIcrs"],rtol=0,atol=1e-10)
            for name in roles:
                chip_ver,px,py=(v,x,y) if name==primary else orion["locate"](wcss[name],anchor)
                hd=hds[name]
                frame=orion["stamp"](hd,chip_ver,wcss[name][chip_ver],px,py,
                                      pams[hd["SCI",chip_ver].header["CCDCHIP"]],np)
                net=frame["net"]/frame["exposure"]
                valid=frame["valid"]
                affine,matrix,fit_error=affine_fit(frame["points"],np)
                unit=float(np.max(np.abs(net))/.375)
                if not np.isfinite(unit) or unit<=0:
                    raise ValueError("Bad portable affine encoding")
                encoded=(.5+net.astype(np.float64)/unit).astype("float32")
                probe=np.where(valid,encoded,.875).astype("float32")
                rates={}
                for r,p,s,f in CONFIG:
                    def data(samples,weights,sky):
                        return coadd([dict(science=samples,weights=weights.astype("float32"),sky=sky,exposure=1.)],
                                     s,p,"gaia",f)
                    actual,aw=data(net,valid,frame["points"])
                    approx,bw=data(net,valid,affine)
                    enc,cw=data(encoded,np.ones_like(valid),affine)
                    altered,dw=data(probe,np.ones_like(valid),affine)
                    np.testing.assert_array_equal(cw,dw)
                    enc=(enc.astype(np.float64)-.5)*unit
                    altered=(altered.astype(np.float64)-.5)*unit
                    geo=grids[s,f][r,48]
                    area=np.full(enc.shape,s*s)
                    integrate_rate=lambda im,w: integrate(im,(w>0)&np.isfinite(im),area,geo)
                    x_actual=integrate_rate(actual,aw)
                    x_approx=integrate_rate(approx,bw)
                    x_enc=integrate_rate(enc,cw)
                    x_alt=integrate_rate(altered,dw)
                    input_rate=row["exposures"][name]["detectorRate"][orion["RADII"].index(r)]
                    original=row["exposures"][name]["changePercent"][orion["CONFIG"].index((s,p,f))][orion["RADII"].index(r)]
                    if min(input_rate,x_actual)<=0 or original is None:
                        raise ValueError("Frozen aperture rates lost")
                    np.testing.assert_allclose(100*(x_actual/input_rate-1),original,rtol=0,atol=2e-5)
                    support,fraction=geo
                    loss=np.abs(cw-bw)[support][fraction>0]
                    mask_delta=float(np.max(loss))
                    input_affine_pp=100*(x_approx-x_actual)/input_rate if x_approx is not None else None
                    encoding_pp=100*(x_enc-x_approx)/input_rate if x_approx is not None and x_enc is not None else None
                    changed_pp=100*(x_alt-x_enc)/input_rate if x_alt is not None and x_enc is not None else None
                    preconditions=(input_affine_pp is not None and abs(input_affine_pp)<=.05 and
                                   encoding_pp is not None and abs(encoding_pp)<=.005 and
                                   changed_pp is not None and abs(changed_pp)<=.005 and mask_delta==0.)
                    rates[r,p,s,f]=dict(radius=r,pixfrac=p,scale=s,phase=f,originalResidualPercent=original,
                                       affineEffectPp=input_affine_pp,encodingEffectPp=encoding_pp,
                                       maskedInputProbeEffectPp=changed_pp,maximumWeightMismatch=mask_delta,
                                       noMaskBridgeEligible=preconditions)
                key=f"ext{v}-{x}-{y}-{name}"
                pair_rows=list(rates.values())
                if any(c["noMaskBridgeEligible"] for c in pair_rows):
                    blobs[f"images/{key}.xisf"]=xsf(encoded,np)
                    if np.any(~valid):
                        blobs[f"controls/{key}-dq-probe.xisf"]=xsf(probe,np)
                rows.append(dict(anchorExtension=v,anchorX=x,anchorY=y,root=name,
                                 affineResidualMaxArcsec=fit_error,inputToReference=matrix.tolist(),
                                 referenceToInput=np.linalg.inv(matrix).tolist(),referenceScaleArcsec=.05,
                                 referenceApertureCenter=[16,16],encodingRatePerUnit=unit,pedestal=.5,
                                 blockedDqSamples=int((~valid).sum()),rows=pair_rows))
    if len(rows)!=44 or sum(len(r["rows"]) for r in rows)!=352:
        raise ValueError("Incomplete paired field")
    meta=dict(schema="BKL046_ORION_ACS_NATIVE_BRIDGE_REFERENCE_V1",rows=rows,
              tests=dict(maxAbsAffineEffectPp=.05,maxAbsEncodingEffectPp=.005,maxAbsMaskedProbePp=.005,
                         requiredApertureWeightMismatch=0.),
              conventionStatus="matrices use zero-based centers; PixInsight sidecar orientation and origin pending witness",
              geometry="33x33 source stamps; comparison in sky aperture at fixed physical scales",
              offlineOnly=True,admissionRequested=False,nativeExecutions=0,scientificClosures=0)
    report=(json.dumps(meta,indent=2,allow_nan=False)+"\n").encode()
    blobs["piano-riferimento.json"]=report
    inventory={name:dict(bytes=len(blob),sha256=sha256(blob).hexdigest()) for name,blob in sorted(blobs.items())}
    blobs["manifest.json"]=(json.dumps(inventory,indent=2)+"\n").encode()
    with zipfile.ZipFile(out/"riferimento.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,blob in sorted(blobs.items()):
            z.writestr(zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0)),blob,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out/"riferimento.zip") as z:
        if z.testzip() is not None or any(z.read(name)!=blob for name,blob in blobs.items()):
            raise ValueError("Fixture archive did not round-trip")
    with (out/"piano-riferimento.json").open("xb") as f:
        f.write(report)


if __name__=="__main__":
    main()

