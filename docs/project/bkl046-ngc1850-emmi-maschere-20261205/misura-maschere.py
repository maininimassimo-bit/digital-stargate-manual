"""Measure optical-image mask apertures in ESO undispersed internal flats."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np
from scipy.ndimage import find_objects, label
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from unlzw3 import unlzw


def read_mask(path, sha):
    wire = path.read_bytes()
    if sha256(wire).hexdigest() != sha:
        raise ValueError(f"{path.name}: original bytes differ")
    with fits.open(BytesIO(unlzw(wire))) as fs:
        hdr = fs[0].header
        if hdr["ESO INS OPTI-9 NO"] != 9 or hdr["ESO INS OPTI-9 TYPE"].strip() != "FREE":
            raise ValueError(f"{path.name}: grism is not free")
        return fs[0].data.astype(float)


def merge_design(design):
    groups = []
    for i, (x, y) in enumerate(design,1):
        for group in reversed(groups):
            if group[-1][1] == x and 0 <= y-group[-1][2] <= 20:
                group.append((i,x,y))
                break
        else:
            groups.append([(i,x,y)])
    return np.array([[np.mean([r[1] for r in g]),np.mean([r[2] for r in g])] for g in groups]), groups


def components(image, threshold):
    lab, _ = label(image > threshold)
    detections = []
    for n, bounds in enumerate(find_objects(lab),1):
        ys,xs = bounds
        h,w=ys.stop-ys.start,xs.stop-xs.start
        if not (2 <= w <= 40 and 10 <= h <= 100):
            continue
        coords=np.argwhere(lab[bounds] == n)
        if len(coords) < 14:
            continue
        cy,cx=coords.mean(axis=0)
        detections.append(dict(center=[float(cx+xs.start),float(cy+ys.start)],box=[w,h],
                               selectedPixels=len(coords),
                               saturationPixels=int(np.sum(image[bounds][lab[bounds]==n]>=32767))))
    return detections


def match(design, observed, groups):
    if not observed:
        return None, []
    xy=np.array([p["center"] for p in observed])
    shifts=(xy[None,:,:]-design[:,None,:]).reshape(-1,2)
    shifts=shifts[np.max(np.abs(shifts),axis=1)<=30]
    if not len(shifts):
        return None, []
    best=None
    for v in shifts:
        dd=cdist(design+v,xy)
        i,j=linear_sum_assignment(np.minimum(dd,6))
        inliers=dd[i,j]<6
        score=(int(inliers.sum()),-float(dd[i[inliers],j[inliers]].sum()))
        if best is None or score>best[0]:
            best=(score,i[inliers],j[inliers])
    _, ii,jj=best
    if not len(ii):
        return None,[]
    shift=np.median(xy[jj]-design[ii],axis=0)
    dd=cdist(design+shift,xy)
    i,j=linear_sum_assignment(np.minimum(dd,6))
    rows=[]
    for a,b in zip(i,j):
        if dd[a,b] >= 6:
            continue
        rows.append(dict(designSlits=[r[0] for r in groups[a]],designCenter=design[a].tolist(),
                         detectorAperture=observed[b],residualPixels=float(dd[a,b])))
    return shift.tolist(),rows


def main():
    source, directory, output = map(Path,sys.argv[1:])
    geometry=json.loads((source/"EMMI-geometria-a.json").read_bytes())["masks"]
    ok=json.loads((source/"EMMI-originali-scaricati.json").read_bytes())["frames"]
    fixed={row["archiveId"]:row["wireSha256"] for row in ok if "wireSha256" in row}
    correction=json.loads((directory/"riscontro-hotfly.json").read_bytes())["frames"]
    fixed.update({row["archiveId"]:row["originalWireSha256"] for row in correction})
    frames=[
        ("2","ONTT.1993-01-04T06:13:03.000",[500,1000,2500,5000]),
        ("3","ONTT.1993-01-04T07:29:01.000",[2500,5000,10000,20000]),
        ("3","ONTT.1993-01-04T07:33:10.000",[2500,5000,10000,20000]),
    ]
    report=[]
    for m,ident,levels in frames:
        p=source/"emmi-direct-fits"/(ident.replace(":","-")+".fits.Z")
        data=read_mask(p,fixed[ident])
        design,groups=merge_design(geometry[m]["slitletCentersPixel"])
        thresholds=[]
        for threshold in levels:
            c=components(data,threshold)
            shift,rows=match(design,c,groups)
            thresholds.append(dict(threshold=threshold,detectedComponents=len(c),shift=shift,
                                   matched=len(rows),apertures=rows))
        report.append(dict(mask=m,id=ident,inputSha256=fixed[ident],nominalEntries=geometry[m]["listedSlitlets"],
                           groupedNominalRegions=len(groups),thresholds=thresholds))
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_NGC1850_EMMI_LAMP_MASK_DIAGNOSTIC_V1",
                       stage="exploratory threshold sensitivity in detector plane",
                       frames=report,onSkyAlignmentEstablished=False),out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
