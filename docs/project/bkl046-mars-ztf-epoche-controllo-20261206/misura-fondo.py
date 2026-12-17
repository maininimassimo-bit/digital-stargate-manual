"""Measure multi-scale matched-sky background changes between real ZTF epochs."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning
import numpy as np


PINS={
    "ripetibilita.json":"ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054",
    "misura-ripetibilita.py":"e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf",
    "epoche.json":"44cd87e5df2350965561e309387263a7981580e4eae438d24ace44ed216dca5e",
}
SCALES=(64,128,256,512)
STRIDE=2


def raw(path):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==PINS[path.name],path
    return data


def maps(reference,control,shift,extent):
    a,dqa,wa,_=reference
    b,dqb,wb,_=control
    center=np.rint(wa.wcs.crpix-1).astype(int)
    offsets=np.arange(-extent//2,extent//2,STRIDE)
    x,y=np.meshgrid(center[0]+offsets,center[1]+offsets)
    assert x.min()>=0 and y.min()>=0 and x.max()<a.shape[1] and y.max()<a.shape[0]
    sky=wa.all_pix2world(np.column_stack((x.ravel(),y.ravel())),0)
    target=wb.all_world2pix(sky,0)+shift
    assert np.isfinite(target).all()
    tx,ty=np.rint(target).astype(int).T
    assert min(tx.min(),ty.min())>=0 and tx.max()<b.shape[1] and ty.max()<b.shape[0]
    tx,ty=tx.reshape(x.shape),ty.reshape(y.shape)
    base=a[y,x]
    other=b[ty,tx]
    common=np.isfinite(base)&np.isfinite(other)&(dqa[y,x]==0)&(dqb[ty,tx]==0)
    return offsets,base,other,common


def plane_scores(blocks,extent):
    if len(blocks)<8:
        return []
    design=np.array([[1,row["centerX"]/extent,row["centerY"]/extent] for row in blocks])
    y=np.array([row["residualDn"] for row in blocks])
    grouping=np.array([(row["blockX"]+row["blockY"])%2 for row in blocks])
    output=[]
    for group in (0,1):
        train=grouping==group
        test=~train
        if train.sum()<4 or test.sum()<4:
            continue
        model,_,rank,_=np.linalg.lstsq(design[train],y[train],rcond=None)
        if rank!=3:
            continue
        centered=y[test]-np.median(y[train])
        after=y[test]-design[test]@model
        output.append(dict(train=int(train.sum()),test=int(test.sum()),
                           constantOnlyP90Dn=float(np.percentile(abs(centered),90)),
                           fittedPlaneP90Dn=float(np.percentile(abs(after),90))))
    return output


def measure(offsets,base,other,common,scale,gain,phase,clipped):
    extent=len(offsets)*STRIDE
    side=scale//STRIDE
    lo_x=phase[0]*side//2
    lo_y=phase[1]*side//2
    rows=[]
    for j,y in enumerate(range(lo_y,len(offsets)-side+1,side)):
        for i,x in enumerate(range(lo_x,len(offsets)-side+1,side)):
            area=np.s_[y:y+side,x:x+side]
            good=common[area]
            if np.count_nonzero(good)<.75*side**2:
                continue
            left=base[area][good]
            right=other[area][good]/gain
            original_count=len(left)
            if clipped:
                keep=(left<=np.percentile(left,90))&(right<=np.percentile(right,90))
                if np.count_nonzero(keep)<.75*len(left):
                    continue
                left,right=left[keep],right[keep]
            delta=right-left
            rows.append(dict(blockX=i,blockY=j,centerX=float(np.mean(offsets[x:x+side])),
                centerY=float(np.mean(offsets[y:y+side])),acceptedSamples=len(left),commonSamples=original_count,
                residualDn=float(np.median(delta))))
    if not rows:
        return dict(status="NO_VALID_BLOCKS",sidePixel=scale,phase=phase,clipBrightTail=clipped,blocks=[])
    values=np.array([v["residualDn"] for v in rows])
    center=np.median(values)
    return dict(status="MEASURED",sidePixel=scale,phase=phase,clipBrightTail=clipped,
                blocks=rows,medianDifferenceDn=float(center),
                spatialP90AboutMedianDn=float(np.percentile(abs(values-center),90)),
                residualRangeDn=[float(values.min()),float(values.max())],planeHoldout=plane_scores(rows,extent))


def main(root,directory,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    evidence=json.loads(raw(directory/"epoche.json"))
    comparisons=json.loads(raw(directory/"ripetibilita.json"))
    readout=directory/"misura-ripetibilita.py"
    raw(readout)
    helper=runpy.run_path(str(readout))
    pins={e["name"]:e["sha256"] for e in evidence["publicFits"]}
    out=[]
    for row in comparisons["fields"]:
        label=row["field"]
        spec=evidence["fields"][label]
        src=root/"BKL046-MARS-ZTF-coppia-continua-v1-input"
        photo=helper["check"](src/(label+"-sci.fits"),spec["reference"]["sourceFitsSha256"])
        dq=helper["check"](src/(label+"-dq.fits"),helper["PINS"][label+"-dq.fits"])
        ref=helper["read_epoch"](photo,dq)
        incoming=directory/("ritagli" if label=="Orion" else "ritagli-m20")
        for spec_epoch,entry in zip(spec["products"],row["controls"],strict=True):
            control=helper["read_epoch"](*(helper["check"](incoming/i,pins[i]) for i in
                                          (spec_epoch["image"],spec_epoch["mask"])))
            assert control[-1]["FILENAME"]==entry["controlHeader"]["FILENAME"]
            gain=float(np.median([item["rawRatios"]["7"] for item in entry["rows"]]))
            shift=np.median([item["displacementPixel"] for item in entry["rows"]],axis=0)
            for extent in ((800,1504) if label=="Orion" else (800,)):
                xy,base,other,common=maps(ref,control,shift,extent)
                rows=[measure(xy,base,other,common,scale,gain,phase,clipped)
                      for scale,phase,clipped in itertools.product(SCALES,((0,0),(0,1),(1,0),(1,1)),(False,True))]
                assert any(v["status"]=="MEASURED" for v in rows)
                out.append(dict(field=label,controlFile=spec_epoch["image"],extentPixel=extent,
                                gainFromR7StellarApertures=gain,wcsResidualMedianShiftPixels=shift.tolist(),
                                commonSampleFraction=float(np.mean(common)),
                                pairedResampling="nearest_control_pixel",tests=rows))
    report=dict(schema="BKL046_MARS_ZTF_BACKGROUND_REAL_EPOCHS_V1",pins=PINS,stridePixel=STRIDE,
                clippedAndUnclippedSupportTested=True,syntheticSecondFrame=False,
                foregroundPhysicsIdentified=False,nativePixInsightExecution=False,rows=out)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
