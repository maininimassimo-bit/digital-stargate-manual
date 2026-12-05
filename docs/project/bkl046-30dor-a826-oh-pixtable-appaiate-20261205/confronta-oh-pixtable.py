"""Compare the OH feature in scibasic pixel tables on matching detector samples."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
parser.add_argument("runtime",type=Path)
parser.add_argument("report",type=Path)
parser.add_argument("--ifu",type=int,choices=range(1,25),required=True)
parser.add_argument("--poses",type=int,choices=range(1,5),nargs="+",required=True)
parser.add_argument("--common",action="store_true")
args=parser.parse_args()
sys.path.insert(0,str(args.runtime))
import numpy as np
from astropy.io import fits

FEATURE=6568.780
HALFSPAN=10.6
BANDS={"blue":[-2.50,-1.25],"core":[-.625,.625],"red":[1.25,2.50]}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read_input(folder,leaf,ifu,raw):
    path=folder/leaf
    expected=json.loads((folder/"riscontro.json").read_bytes())["products"][leaf]
    if digest(path)!=expected:
        raise ValueError(f"{path}: hash differs from archived scibasic receipt")
    with fits.open(path,memmap=True) as hdus:
        header=hdus[0].header
        exptime=float(header["EXPTIME"])
        if (header["EXTNAME"]!=f"CHAN{ifu:02}" or header["ARCFILE"]!=raw+".fits"
            or exptime<=0 or hdus["data"].header["BUNIT"]!="count"
            or hdus["lambda"].header["BUNIT"]!="Angstrom"):
            raise ValueError(f"{path}: source identity or units differ")
        wave,data,var,dq,origin=(hdus[x].data.reshape(-1) for x in ("lambda","data","stat","dq","origin"))
        keep=np.flatnonzero(np.isfinite(wave)&(abs(wave-FEATURE)<=HALFSPAN))
        ids=origin[keep].astype(np.uint32)
        order=np.argsort(ids)
        ids=ids[order]
        if len(ids)<1 or np.any(ids[1:]==ids[:-1]):
            raise ValueError(f"{path}: wavelength window has absent or repeated detector identifiers")
        bands=(wave[keep][order].astype(float),data[keep][order].astype(float)/exptime,
               var[keep][order].astype(float),dq[keep][order])
        return ids,bands,{"raw":raw,"dateObs":header["DATE-OBS"],"exptimeSeconds":exptime,
                          "filename":path.relative_to(args.project).as_posix(),"sha256":expected,
                          "rowsInWindow":len(ids)}


def stats(values):
    if not values.size:
        return {"n":0}
    p10,med,p90=np.quantile(values,[.1,.5,.9])
    return {"n":len(values),"p10":float(p10),"median":float(med),"p90":float(p90),
            "positive":int(np.count_nonzero(values>0))}


def compare(sky,science):
    ids,base,pair=np.intersect1d(sky[0],science[0],assume_unique=True,return_indices=True)
    slc=ids&63
    if np.any(((ids>>6)&31)!=args.ifu) or np.any(slc<1) or np.any(slc>48):
        raise ValueError("Encoded detector coordinates do not match chosen IFU")
    a,b=([column[idx] for column in item[1]] for idx,item in ((base,sky),(pair,science)))
    valid=(a[3]==0)&(b[3]==0)&np.isfinite(a[1])&np.isfinite(b[1])&(
        np.isfinite(a[2])&np.isfinite(b[2])&(a[2]>=0)&(b[2]>=0))
    metrics={}
    for offset in (-8,0,8):
        rows=[]
        for number in range(1,49):
            values=[]
            counts=[]
            for low,high in BANDS.values():
                floor,ceiling=FEATURE+offset+low,FEATURE+offset+high
                selected=valid&(slc==number)&(a[0]>=floor)&(a[0]<=ceiling)&(b[0]>=floor)&(b[0]<=ceiling)
                counts.append(int(selected.sum()))
                if counts[-1]<8:
                    break
                values.append([float(np.median(column[selected])) for column in (a[1],b[1])])
            if len(values)==3:
                sky_index,science_index=(values[1][x]-.5*(values[0][x]+values[2][x]) for x in (0,1))
                rows.append({"slice":number,"bandCountsBlueCoreRed":counts,"skyCountPerSecond":sky_index,
                             "scienceCountPerSecond":science_index,"scienceMinusSky":science_index-sky_index})
        metrics[str(offset)]={"slicesCompared":len(rows),"slices":rows}
        for name in ("skyCountPerSecond","scienceCountPerSecond","scienceMinusSky"):
            metrics[str(offset)][name]=stats(np.array([row[name] for row in rows]))
    return {"matchedDetectorRows":int(ids.size),"jointGoodRows":int(valid.sum()),"centreOffsetsA":metrics}


def compare_common(dataset):
    identifiers=dataset[0][0]
    for item in dataset[1:]:
        identifiers=np.intersect1d(identifiers,item[0],assume_unique=True)
    slc=identifiers&63
    if np.any(((identifiers>>6)&31)!=args.ifu) or np.any(slc<1) or np.any(slc>48):
        raise ValueError("Encoded detector coordinates do not match chosen IFU")
    samples=[]
    for ids,bands,_ in dataset:
        indices=np.searchsorted(ids,identifiers)
        samples.append([value[indices] for value in bands])
    wave,flux,var,dq=(np.array(group) for group in zip(*samples,strict=True))
    valid=(np.isfinite(wave)&np.isfinite(flux)&np.isfinite(var)&(var>=0)&(dq==0)).all(axis=0)
    by_offset={}
    for offset in (-8,0,8):
        in_band=[((wave>=FEATURE+offset+low)&(wave<=FEATURE+offset+high)).all(axis=0)&valid
                 for low,high in BANDS.values()]
        rows=[]
        for number in range(1,49):
            mask=[(slc==number)&selected for selected in in_band]
            counts=[int(part.sum()) for part in mask]
            if min(counts)<8:
                continue
            blue,core,red=(np.median(flux[:,selected],axis=1) for selected in mask)
            contrasts=core-.5*(blue+red)
            rows.append({"slice":number,"bandCountsBlueCoreRed":counts,
                         "skyCountPerSecond":float(contrasts[0]),
                         "posesCountPerSecond":contrasts[1:].tolist(),
                         "posesMinusSky":(contrasts[1:]-contrasts[0]).tolist()})
        by_offset[str(offset)]={"slices":rows,"slicesCompared":len(rows),
             "posesMinusSky":[stats(np.array([row["posesMinusSky"][i] for row in rows]))
                             for i in range(len(dataset)-1)]}
    return {"detectorRowsCommon":int(identifiers.size),"jointGoodRows":int(valid.sum()),
            "centreOffsetsA":by_offset}


root=args.project
ifu=args.ifu
leaf=f"PIXTABLE_SKY_0001-{ifu:02}.fits"
sky=read_input(root/f"BKL046-30Dor-A826-scibasic-24IFU-20261205/IFU-{ifu:02}",leaf,ifu,
               "MUSE.2014-08-19T08:39:12.569")
science_root=root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205"
branches=json.loads((science_root/"ingressi-statici.json").read_bytes())["orderedBranches"]
results={}
ordered_poses=sorted(set(args.poses))
dataset=[sky]
for pose in ordered_poses:
    leaf=f"PIXTABLE_OBJECT_0001-{ifu:02}.fits"
    raw=branches[pose-1]["identifier"]
    science=read_input(science_root/f"base-scientifica/posa-{pose:02}/IFU-{ifu:02}",leaf,ifu,raw)
    results[str(pose)]={"science":science[2],"paired":compare(sky,science)}
    dataset.append(science)
report={"ifu":ifu,"sky":sky[2],"featureCentreAirAngstrom":FEATURE,"results":results,
        "scope":"calibrated detector pixel samples before flux calibration, sky subtraction and drizzle",
        "registeredCelestialAperture":False,"scientificEquivalenceVerified":False}
if args.common:
    report["common"]={"orderedPoses":ordered_poses,"measurement":compare_common(dataset)}
with args.report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({pose:{k:r["scienceMinusSky"] for k,r in value["paired"]["centreOffsetsA"].items()}
                  for pose,value in results.items()}))