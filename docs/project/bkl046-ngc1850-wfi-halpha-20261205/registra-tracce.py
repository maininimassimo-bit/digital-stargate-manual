"""Diagnostic affine registration of WFI slitless trace centroids against Gaia."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree


def trace_catalog(images):
    found=[]
    chips={}
    for image in images[1:]:
        data=image.data.astype(np.float32)*image.header.get("BSCALE",1)+image.header.get("BZERO",0)
        h=image.header
        name=h["EXTNAME"]
        offset=np.array([h["CRVAL1"],h["CRVAL2"]])+np.array([1-h["CRPIX1"],1-h["CRPIX2"]])*np.array([h.get("CDELT1",1),h.get("CDELT2",1)])
        step=np.array([h.get("CDELT1",1),h.get("CDELT2",1)])
        if not np.all(np.abs(step)==1):
            raise ValueError(f"{name}: unexpected mosaic pixel step")
        sz=np.array([h["NAXIS1"],h["NAXIS2"]])
        chips[name]=(offset,step,sz)
        # Match broadened compact traces without assigning a particular wavelength.
        smooth=gaussian_filter(data,(1.6,4.0))
        smooth-=gaussian_filter(data,(8,18))
        mid=smooth[80:-80:4,80:-80:4]
        noise=1.4826*np.median(np.abs(mid-np.median(mid)))
        y,x=np.where((smooth==maximum_filter(smooth,(13,27))) & (smooth>9*noise))
        good=(x>=80)&(x<=sz[0]-81)&(y>=40)&(y<=sz[1]-41)
        y,x=y[good],x[good]
        best=np.argsort(-smooth[y,x],kind="stable")
        gy,gx=np.mgrid[-4:5,-12:13]
        count=0
        for i in best:
            ix,iy=int(x[i]),int(y[i])
            local=data[iy-4:iy+5,ix-12:ix+13]
            if local.max()>=65000:
                continue
            weight=np.maximum(local-np.median(local),0)
            if weight.sum()<=0:
                continue
            px=np.array([ix+np.sum(gx*weight)/weight.sum(),iy+np.sum(gy*weight)/weight.sum()])
            found.append((float(smooth[iy,ix]/noise),(offset+px*step).tolist()))
            count+=1
            if count==70:
                break
    return np.array([r[1] for r in sorted(found,reverse=True)]),chips


def main():
    directory, common, file, output = map(Path,sys.argv[1:])
    sys.path.insert(0,str(common))
    from registra import triangles, similarity, pairs, fit_affine, propagate
    anchor=SkyCoord(77.16,-68.86,unit="deg")
    with (directory/"gaia-wfi.csv").open(newline="",encoding="utf-8-sig") as f:
        rows=[r for r in csv.DictReader(f) if r["duplicated_source"]=="0"
              and float(r["ruwe"])<1.6 and all(np.isfinite(float(r[k])) for k in ("pmra","pmdec"))]
    with (common/"gaia-sorgente-617.csv").open(newline="",encoding="utf-8-sig") as f:
        target_row,=csv.DictReader(f)
    with fits.open(file,memmap=True,do_not_scale_image_data=True) as images:
        h=images[0].header
        ident=h["ARCFILE"].removesuffix(".fits")
        center=SkyCoord(float(h["RA"]),float(h["DEC"]),unit="deg")
        year=Time(ident.removeprefix("WFI."),format="isot",scale="utc").jyear
        points,chips=trace_catalog(images)
    sky=SkyCoord([float(r["ra"]) for r in rows],[float(r["dec"]) for r in rows],unit="deg")
    rows=[row for row,sep in zip(rows,center.separation(sky).deg) if sep<=.43]
    xy=propagate(rows,anchor,year)
    train=np.array([sha256(r["source_id"].encode("ascii")).digest()[0]%4!=0 for r in rows])
    gt,gv=xy[train],xy[~train]
    ids=[r["source_id"] for r,t in zip(rows,train) if t]
    held=[r["source_id"] for r,t in zip(rows,train) if not t]
    catalog_descriptor,catalog_tri,catalog_len=triangles(gt[:130],25,750)
    im_descriptor,im_tri,im_len=triangles(points[:52],100,3200)
    _,near=cKDTree(catalog_descriptor).query(im_descriptor,k=9,distance_upper_bound=.0038)
    ctree=cKDTree(gt)
    score=(-1,float("-inf"))
    fit=None
    for i,candidates in enumerate(near):
        for j in candidates:
            if j==len(catalog_len) or not .228<=catalog_len[j]/im_len[i]<=.248:
                continue
            a,b=similarity(points[im_tri[i]],gt[catalog_tri[j]])
            hit=pairs(points[:115],gt,ctree,(a,b),2.0)
            merit=(len(hit),-sum(r[2]**2 for r in hit))
            if merit>score:
                score=merit
                fit=(a,b)
    if score[0]<14:
        diagnostics=dict(status="NO_CREDIBLE_TRACE_REGISTRATION",bestTrainCount=score[0])
    else:
        for tolerance in (2.1,1.8,1.6):
            rr=pairs(points,gt,ctree,fit,tolerance)
            fit=fit_affine(points[[x[0] for x in rr]],gt[[x[1] for x in rr]])
        a,b=fit
        near_tr,_=ctree.query(points@a+b)
        sample=np.flatnonzero(near_tr>2.6)
        check=pairs(points[sample],gv,cKDTree(gv),fit,2.1)
        chk=[dict(sourceId=held[j],pixel=points[sample[i]].tolist(),residualArcsec=err)
             for i,j,err in check]
        r=np.array([x["residualArcsec"] for x in chk])
        good=(len(r)>=15 and np.median(r)<=.8 and max(r)<=2.1)
        target=propagate([target_row],anchor,year)[0]
        pix=(target-b)@np.linalg.inv(a)
        where=[]
        for name,(offset,step,size) in chips.items():
            pos=(pix-offset)/step
            if np.all(pos>=0) and np.all(pos<size):
                where.append(dict(chip=name,pixelZeroOrigin=pos.tolist(),rawBounds=size.tolist()))
        diagnostics=dict(status="TRACE_CENTER_PLATE_MATCH" if good else "HELD_OUT_INSUFFICIENT",
                         trainingMatches=[dict(sourceId=ids[j],pixel=points[i].tolist(),residualArcsec=err)
                                          for i,j,err in rr],
                         heldOutMatches=chk,scaleArcsecPerPixel=np.linalg.svd(a,compute_uv=False).tolist(),
                         source617ApproximateTraceCenterMosaic=pix.tolist(),source617ChipCandidates=where,
                         tangentAffine=a.tolist(),tangentOffset=b.tolist())
    report=dict(schema="BKL046_NGC1850_WFI_TRACE_REGISTRATION_DIAGNOSTIC_V1",archiveId=ident,
                detections=len(points),gaiaStars=len(rows),registration=diagnostics,
                wavelengthAt617Qualified=False,spectrumExtracted=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
