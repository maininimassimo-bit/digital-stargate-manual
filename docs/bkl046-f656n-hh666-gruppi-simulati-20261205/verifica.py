"""Count three-group support in a nominal two-chip TR16 footprint."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
PRIOR=ROOT/"BKL046-F656N-HH666-sovrapposizione-orientamento-20261205"
CODE="b3fc8ef40e84c15ba110068fa7f75e45f5d6a11ce8ddceda99731d56cdbc4dad"
BASE="23a03b7688a81396590028557871021ebb0b3a6ab3912f23a6f65732b3c75701"


def read(path,pin):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def model(np, points, source_chips):
    angles=np.deg2rad(np.arange(0,360,.25))
    sn,cs=np.sin(angles)[:,None],np.cos(angles)[:,None]
    east,north=points.T
    xc=east[None]*cs+north[None]*sn
    yc=-east[None]*sn+north[None]*cs
    theta=np.deg2rad(86.1)
    v=yc/np.sin(theta)
    u=xc-v*np.cos(theta)
    near=(np.abs(u)<81)&(np.abs(v)<81)&(np.abs(v)>=.6)
    results={}
    for mirrored in (False,True):
        pixel_x=np.floor((( (-u if mirrored else u)+81)/162)*4096).astype(int)
        for flipped_labels in (False,True):
            predicted=np.where(v>=0,2,1) if flipped_labels else np.where(v>=0,1,2)
            offset=np.where(v>=0,v-.6,v+81)
            pixel_y=np.floor(offset/80.4*2051).astype(int)
            group=((73856093*(pixel_x//96))^(19349663*(pixel_y//96)))%3
            scenario=f"mirroredX-{mirrored}_reversedChipLabels-{flipped_labels}"
            results[scenario]={}
            for name,keep in (("allowCrossChip",near),("sameChipOnly",near & (predicted==source_chips))):
                counts=np.stack([(keep & (group==k)).sum(axis=1) for k in range(3)],axis=1)
                totals=counts.sum(axis=1)
                min_group=counts.min(axis=1)
                maximum=int(min_group.max())
                best=np.flatnonzero(min_group==maximum)
                best_index=int(best[np.argmax(totals[best])])
                results[scenario][name]=dict(totalMin=int(totals.min()),totalMax=int(totals.max()),
                                             anglesAtLeast60Total=int((totals>=60).sum()),
                                             largestMinimumOfThreeGroups=maximum,
                                             anglesAllGroupsAtLeast20=int((min_group>=20).sum()),
                                             bestGroups=counts[best_index].tolist(),
                                             bestSampledAngleDegrees=best_index/4)
    return results


def main():
    runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    source=PRIOR/"verifica.py"
    baseline=json.loads(read(PRIOR/"riscontro.json",BASE))
    text=read(source,CODE).decode()
    anchor='        result[key]=dict(publicStamps=len(samples),nominalRhombusAndPaddedScenarios=envelopes(np,samples))'
    if text.count(anchor)!=1:
        raise ValueError("Frozen instrumentation anchor differs")
    text=text.replace(anchor,anchor+'\n        grouped[key]=model(np,samples,np.r_[np.ones(len(p1),dtype=int),np.full(len(p2),2,dtype=int)])')
    end=text.rindex('    with output.open("x"')
    tail=text.index('\n\n\nif __name__',end)
    text=text[:end]+"    check_orientation_baseline(report)\n"+text[tail:]
    grouped={}
    def check_orientation_baseline(report):
        if json.loads(json.dumps(report))!=baseline:
            raise ValueError("Public orientation baseline differs")
    env=dict(__name__="hh666_group_screen",__file__=str(source),grouped=grouped,model=model,check_orientation_baseline=check_orientation_baseline)
    old=sys.argv
    try:
        sys.argv=[str(source),str(runtime),str(scipy),str(output)]
        exec(compile(text,str(source),"exec"),env)
        env["main"]()
    finally:
        sys.argv=old
    report=dict(schema="BKL046_HH666_TR16_SIMULATED_GROUP_SUPPORT_V1",
                publicOrientationBaselineSha256=BASE,simulatedTarget="IFAG05030",
                nominalSideArcsec=162,nominalInteriorDegrees=86.1,nominalChipGapArcsec=1.2,
                pixelGroupBlockSize=96,rollSamplingDegrees=.25,results=grouped,
                realWcsVerified=False,realChipAndDqVerified=False,scientificClosures=0)
    with output.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
