"""Register direct EMMI images locally against Gaia DR3, withholding stars by ID."""
import csv
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
import astropy.units as u
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree
from unlzw3 import unlzw


def read_gaia(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def propagate(rows, center, year):
    sources = SkyCoord([float(r["ra"]) for r in rows], [float(r["dec"]) for r in rows], unit="deg")
    east, north = center.spherical_offsets_to(sources)
    pm = np.array([[float(r[key]) for key in ("pmra","pmdec")] for r in rows])
    return np.column_stack((east.arcsec,north.arcsec)) + (year-2016)*pm/1000


def detections(raw):
    data = raw.astype(float)
    smooth = gaussian_filter(data, 1.4) - gaussian_filter(data, 7)
    noise = 1.4826*np.median(np.abs(smooth-np.median(smooth)))
    yy,xx=np.where((smooth == maximum_filter(smooth,9)) & (smooth > 8*noise))
    use = (xx > 23) & (xx < data.shape[1]-24) & (yy > 23) & (yy < data.shape[0]-24)
    yy,xx=yy[use],xx[use]
    order=np.argsort(-smooth[yy,xx],kind="stable")
    found=[]
    for i in order:
        x,y=int(xx[i]),int(yy[i])
        stamp=data[y-4:y+5,x-4:x+5]
        if stamp.max() >= 32767:
            continue
        gy,gx=np.mgrid[-4:5,-4:5]
        background=np.median(stamp[(gx*gx+gy*gy)>=16])
        weight=np.maximum(stamp-background,0)*(gx*gx+gy*gy<=16)
        if weight.sum() <= 0:
            continue
        found.append([x+(weight*gx).sum()/weight.sum(),y+(weight*gy).sum()/weight.sum()])
        if len(found)==260:
            break
    return np.array(found)


def triangles(points, min_edge, max_edge):
    ix=np.array(list(combinations(range(len(points)),3)),dtype=np.int32)
    p=points[ix]
    edges=np.stack((np.linalg.norm(p[:,1]-p[:,2],axis=1),
                    np.linalg.norm(p[:,0]-p[:,2],axis=1),
                    np.linalg.norm(p[:,0]-p[:,1],axis=1)),axis=1)
    order=np.argsort(edges,axis=1)
    edges=np.take_along_axis(edges,order,axis=1)
    low, middle, high=edges.T
    valid=(low>min_edge)&(high<max_edge)&(low/high>0.22)&((middle-low)/high>0.023)&((high-middle)/high>0.023)
    return np.column_stack((low[valid]/high[valid],middle[valid]/high[valid])),np.take_along_axis(ix,order,axis=1)[valid],high[valid]


def similarity(a,b):
    ca,cb=a.mean(axis=0),b.mean(axis=0)
    x,y=a-ca,b-cb
    u,s,v=np.linalg.svd(x.T@y)
    r=u@v*s.sum()/np.sum(x*x)
    return r,cb-ca@r


def pairs(points, gaia, query_tree, transform, tolerance):
    a,b=transform
    transformed=points@a+b
    distance,index=query_tree.query(transformed,distance_upper_bound=tolerance)
    order=np.argsort(distance,kind="stable")
    used=set()
    found=[]
    for i in order:
        j=int(index[i])
        if j==len(gaia):
            break
        if j not in used:
            used.add(j)
            found.append((i,j,float(distance[i])))
    return found


def fit_affine(points, refs):
    m=np.linalg.lstsq(np.column_stack((points,np.ones(len(points)))),refs,rcond=None)[0]
    return m[:2],m[2]


def solve(points, xy, source_ids, scale_limits):
    tr=np.array([sha256(str(i).encode("ascii")).digest()[0] % 4 != 0 for i in source_ids])
    gt,gv=xy[tr],xy[~tr]
    ids=source_ids[tr]
    valid_ids=source_ids[~tr]
    t_train=cKDTree(gt)
    desc,cidx,length=triangles(gt[:125],17,350)
    image_desc,iidx,ilength=triangles(points[:43],38,760)
    tree=cKDTree(desc)
    d, match=tree.query(image_desc,k=6,distance_upper_bound=.0045)
    elite=None
    best=(-1,float("-inf"))
    for i, potential in enumerate(match):
        for j in potential:
            if j==len(desc) or not scale_limits[0] <= length[j]/ilength[i] <= scale_limits[1]:
                continue
            t=similarity(points[iidx[i]],gt[cidx[j]])
            match_set=pairs(points[:115],gt,t_train,t,1.30)
            n=len(match_set)
            if n < best[0]:
                continue
            cost=-sum(x[2]**2 for x in match_set)
            if (n,cost)>best:
                best=(n,cost)
                elite=t
    if elite is None or best[0]<14:
        raise ValueError(f"No credible blind match: {best[0]}")
    for tolerance in (2.1,1.5,1.05):
        hits=pairs(points,gt,t_train,elite,tolerance)
        if len(hits)<14:
            raise ValueError("Too few training matches")
        elite=fit_affine(points[[x[0] for x in hits]],gt[[x[1] for x in hits]])
    hit=pairs(points,gt,t_train,elite,1.05)
    used={i for i,_,_ in hit}
    train_near,_=t_train.query(points@elite[0]+elite[1])
    unused=[k for k in range(len(points)) if k not in used and train_near[k]>2.5]
    check=pairs(points[unused],gv,cKDTree(gv),elite,1.8)
    return elite, hit, ids, check, valid_ids, unused


def main():
    directory, source, outfile = map(Path,sys.argv[1:])
    receipt=json.loads((source/"EMMI-originali-scaricati.json").read_bytes())
    plan_value=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_value)
    center=SkyCoord(*plan["pointReference"],unit="deg")
    cats=read_gaia(directory/"gaia.csv")
    targets=read_gaia(directory/"gaia-sorgente-617.csv")
    catalog=[r for r in cats if r["source_id"]!=plan["targetGaia"] and r["duplicated_source"]=="0"
             and float(r["ruwe"])<1.6 and all(np.isfinite(float(r[k])) for k in ("pmra","pmdec"))][:1200]
    source_ids=np.array([int(r["source_id"]) for r in catalog],dtype=np.int64)
    results=[]
    for row in receipt["frames"][:3]:
        ident=row["archiveId"]
        wire=(source/"emmi-direct-fits"/(ident.replace(":","-")+".fits.Z")).read_bytes()
        if sha256(wire).hexdigest()!=row["wireSha256"]:
            raise ValueError("Pinned FITS transfer differs")
        with fits.open(BytesIO(unlzw(wire))) as fs:
            data,h=fs[0].data,fs[0].header
            year=Time(ident.removeprefix("ONTT."),format="isot",scale="utc").jyear
            points=detections(data)
        xy=propagate(catalog,center,year)
        row_result=dict(id=ident,detectedStars=len(points),date=h["DATE-OBS"])
        try:
            t, train, ids, check, held, unused=solve(points,xy,source_ids,plan["historicalScaleArcsecPerUnbinnedPixel"])
            a,b=t
            sv=np.linalg.svd(a,compute_uv=False)
            check_rows=[dict(id=str(held[j]),pixel=points[unused[i]].tolist(),residualArcsec=res) for i,j,res in check]
            r=[x["residualArcsec"] for x in check_rows]
            accepted=(len(r)>=plan["requiresAtLeastIndependentValidationStars"]
                      and max(r)<=plan["maxValidationResidualArcsec"]
                      and np.median(r)<=plan["medianValidationResidualMaxArcsec"]
                      and sv.min()/sv.max()>=plan["jacobianRelativeScaleLimits"][0])
            target=propagate(targets,center,year)[0]
            target_px=(target-b)@np.linalg.inv(a)
            row_result.update(accepted=bool(accepted),scaleArcsecPerPixel=sv.tolist(),
                tangentAffine=a.tolist(),tangentOffset=b.tolist(),source617PixelZeroOrigin=target_px.tolist(),
                trainingMatches=[dict(id=str(ids[j]),pixel=points[i].tolist(),residualArcsec=res) for i,j,res in train],
                heldOutMatches=check_rows)
        except ValueError as exc:
            row_result.update(accepted=False,error=str(exc))
        results.append(row_result)
    report=dict(schema="BKL046_NGC1850_EMMI_DIRECT_ASTROMETRY_V1",planSha256=sha256(plan_value).hexdigest(),
                gaiaSha256=sha256((directory/"gaia.csv").read_bytes()).hexdigest(),
                directFrames=results,slitRegistrationQualified=False,spectrumExtracted=False)
    with outfile.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
