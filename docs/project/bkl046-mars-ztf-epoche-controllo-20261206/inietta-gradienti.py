"""Measure response and leakage for preselected gradients on real ZTF epoch differences."""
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
    "misura-fondo.py":"86dc8feeed14d3a6d791ac29c0467993fadeea272d455493816cba0c036a14f1",
    "epoche.json":"44cd87e5df2350965561e309387263a7981580e4eae438d24ace44ed216dca5e",
    "ripetibilita.json":"ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054",
}
AMPS=(0.,1.,3.,6.)
PERIODS=(128,512)
SIDES=(32,64)
PHASES=((0,0),(0,1),(1,0),(1,1))
EXTENT=800


def read(d,name):
    raw=(d/name).read_bytes()
    assert sha256(raw).hexdigest()==PINS[name]
    return raw


def stamps(offsets,diff,mask,side,phase):
    n=side//2
    for j,y in enumerate(range(phase[1]*n//2,len(offsets)-n+1,n)):
        for i,x in enumerate(range(phase[0]*n//2,len(offsets)-n+1,n)):
            area=np.s_[y:y+n,x:x+n]
            good=mask[area]
            if np.count_nonzero(good)<.75*n**2:
                continue
            xx, yy=np.meshgrid(offsets[x:x+n],offsets[y:y+n])
            yield (i+j)%2,xx[good]/EXTENT,yy[good]/EXTENT,diff[area][good]


def simulate(blocks,period,angle,phase_dn):
    direction=np.deg2rad(angle)
    normal=[]
    signal=[]
    for group,x,y,delta in blocks:
        injection=np.sin((x*np.cos(direction)+y*np.sin(direction))*EXTENT*(2*np.pi/period)+phase_dn)
        normal.append((group,float(np.mean(x)),float(np.mean(y)),float(np.median(injection))))
        signal.append([float(np.median(delta+amp*injection)) for amp in AMPS])
    data=np.asarray(normal)
    y=np.asarray(signal)
    X=np.column_stack((np.ones(len(data)),data[:,1:]))
    results=[]
    for g in (0,1):
        train=data[:,0]==g
        test=~train
        if train.sum()<12 or test.sum()<12:
            continue
        fit,_,rank,_=np.linalg.lstsq(X[train],y[train],rcond=None)
        null,_,rank0,_=np.linalg.lstsq(X[train,:-1],y[train],rcond=None)
        if rank!=4 or rank0!=3:
            continue
        baseline=fit[-1,0]
        for i,amp in enumerate(AMPS):
            full_rms=np.sqrt(np.mean((X[test]@fit[:,i]-y[test,i])**2))
            plane_rms=np.sqrt(np.mean((X[test,:-1]@null[:,i]-y[test,i])**2))
            results.append(dict(trainingGridParity=g,train=int(train.sum()),test=int(test.sum()),
                injectedAmplitudeDn=amp,totalFittedAmplitudeDn=float(fit[-1,i]),
                measuredIncrementDn=float(fit[-1,i]-baseline),nullAmplitudeDn=float(baseline),
                heldOutWaveRmsDn=float(full_rms),heldOutPlaneRmsDn=float(plane_rms)))
    return results


def main(root,directory,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    evidence=json.loads(read(directory,"epoche.json"))
    comparisons=json.loads(read(directory,"ripetibilita.json"))
    read(directory,"misura-fondo.py")
    background=runpy.run_path(str(directory/"misura-fondo.py"))
    background["raw"](directory/"misura-ripetibilita.py")
    helper=runpy.run_path(str(directory/"misura-ripetibilita.py"))
    pins={r["name"]:r["sha256"] for r in evidence["publicFits"]}
    rows=[]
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
            xy,left,right,common=background["maps"](ref,control,shift,EXTENT)
            diff=right/gain-left
            configurations=[]
            for side,phase in itertools.product(SIDES,PHASES):
                blocks=list(stamps(xy,diff,common,side,phase))
                for period,angle,wave_phase in itertools.product(PERIODS,(0,45),(0,np.pi/2)):
                    fitted=simulate(blocks,period,angle,wave_phase)
                    configurations.append(dict(side=side,phase=phase,period=period,angleDeg=angle,
                                               wavePhaseRad=wave_phase,blockCount=len(blocks),fits=fitted))
            rows.append(dict(field=label,controlFile=spec_epoch["image"],configurations=configurations))
    report=dict(schema="BKL046_MARS_ZTF_BACKGROUND_GRADIENT_RECOVERY_V1",pins=PINS,
                realEpochDifferenceUsed=True,gradientInjectedIntoMatchedPixelDifferences=True,
                waveDirectionAndPhaseSupplied=True,falseAlarmProbabilityEstimated=False,
                nativePixInsightExecution=False,scientificClosuresAdded=0,rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
