"""Freeze a controlled injection matrix in sky patches of four short F814W frames."""
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
baseline=Path(r"O:\BKL046-ACS11677-F814W-mask-v1")
compact=run_path(str(baseline/"congela-coorte-artefatti.py"))
np=compact["np"]
seed=671049
levels=(15,30,60,120)
templates={"compact":[(0,0,1.)],"line":[(-1,-1,.65),(0,0,1.),(1,1,.35)]}
repetitions=12
minimum_separation=2.5
offsets=[(profile,peak,i) for profile in templates for peak in levels for i in range(repetitions)]
offsets += [("sham",0,i) for i in range(repetitions)]


def blank(frame,xy):
    cut=compact["window"](frame,xy)
    if cut is None:
        return False
    z,e,q=cut
    in_core=compact["r2"]<=8
    return q[in_core].all() and np.max(np.abs(z[in_core])/e[in_core])<4.5


def points(frames,rng):
    accepted=[]
    centers=[]
    for root,planes in frames.items():
        for ext,f in planes.items():
            height,width=f[0].shape
            grid=np.column_stack((rng.integers(24,width-24,size=12000),rng.integers(24,height-24,size=12000)))
            world=f[3].all_pix2world(grid,0)
            coordinates={r:{i:v[3].all_world2pix(world,0,quiet=True) for i,v in rows.items()}
                         for r,rows in frames.items() if r!=root}
            roster=[]
            for k,xy in enumerate(grid):
                if not blank(f,xy):
                    continue
                p=world[k]
                if centers:
                    d=(np.asarray(centers)-p)*[np.cos(np.deg2rad(p[1])),1]
                    if np.min(np.linalg.norm(d,axis=1))*3600<minimum_separation:
                        continue
                replicated=[r for r,coords in coordinates.items() if
                            sum(blank(frames[r][i],pos[k]) for i,pos in coords.items())==1]
                if len(replicated)<2:
                    continue
                centers.append(p)
                roster.append(([int(v) for v in xy],p.tolist(),replicated))
                if len(roster)==len(offsets):
                    break
            assert len(roster)==len(offsets),(root,ext,len(roster))
            assignments=rng.permutation(len(offsets))
            for pos,k in zip(roster,assignments,strict=True):
                xy,sky,others=pos
                profile,peak,trial=offsets[k]
                footprint=[[xy[0]+dx,xy[1]+dy,factor*peak]
                           for dx,dy,factor in templates.get(profile,[(0,0,1.)])]
                accepted.append(dict(root=root,ext=ext,chip=int(f[4]),xy=xy,sky=sky,otherBlankVisits=others,
                                     profile=profile,peak=peak,trial=int(trial),footprint=footprint))
    return accepted


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    with ExitStack() as stack:
        pins,frames=compact["load"](stack)
        trials=points(frames,np.random.default_rng(seed))
    assert len(trials)==8*len(offsets)
    report=dict(schema="F814W_CALIBRATED_CHARGE_INJECTIONS_V1",randomSeed=seed,
                inputPins=pins,templates=templates,peaksElectron=levels,minSeparationArcsec=minimum_separation,
                minimumOtherBlankVisits=2,minimumChecksPerChipBin=repetitions,
                noiseRule="Add deposited charge to SCI and add its shot variance to ERR in quadrature",
                originalFITSChanged=False,anyEvaluationMaskUsedForPlacement=False,placements=trials)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"protocollo-iniezioni.json"
    if verify:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(len(trials),compact["sha"](out))

if __name__=="__main__":
    main()
