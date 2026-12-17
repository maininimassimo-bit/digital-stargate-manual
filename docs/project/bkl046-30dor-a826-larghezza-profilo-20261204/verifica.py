"""Compare shifts and broadenings of matched MUSE profiles with the central channels held out."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root,work,runtime,output=map(Path,sys.argv[1:])
prior=root/"BKL046-30Dor-A826-spostamento-spettrale-20261204"
source=prior/"verifica.py"
pin="71787ece8d186b2504b49753088d5700c91f73365d0bd5ed52e678ce432c2712"
raw=source.read_bytes()
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Reference extractor hash")
prefix=raw.decode().split("\n# Same measured profile",1)[0].replace(
    "root, work, runtime, output = map(Path, sys.argv[1:])", "root, work, runtime, output = paths")
ctx={"paths":(root,work,runtime,output)}
exec(compile(prefix,str(source),"exec"),ctx)
np,cubes,target,distance,wave=(ctx[k] for k in ("np","cubes","target","distance","wave"))
contrast=ctx["compute_contrast"]
channel=np.arange(-10,11)
core=abs(channel)<=2
safe=abs(channel)<=7
splits={"inner":(abs(channel)>=3)&(abs(channel)<=5),
        "outer":(abs(channel)>=5)&(abs(channel)<=7)}
step=.025
offsets=np.linspace(-3.125,3.125,251)
shifts=np.linspace(-.5,.5,41)
widths=np.linspace(0,1.25,11)
kernels={}
for width in widths:
    weights=np.exp(-.5*(offsets/width)**2) if width else np.asarray(offsets==0,dtype=float)
    kernels[float(width)]=weights/weights.sum()

def model(ws,source,wd,shift,width):
    coords=wd[safe,None]+shift+offsets
    if coords.min()<ws.min() or coords.max()>ws.max():
        raise ValueError("Convolution would extrapolate")
    return np.einsum("ij,j->i",np.interp(coords,ws,source),kernels[width])

def solve(ws,source,wd,data):
    template={(float(s),float(w)):model(ws,source,wd,s,w) for s in shifts for w in widths}
    best={}
    x=(wd[safe]-wd[10])/10
    for label, selection in splits.items():
        training=selection[safe]
        remaining=~(training|core[safe])
        for variant in ("shift","shift_width"):
            winner=None
            for (shift,width),profile in template.items():
                if variant=="shift" and width:
                    continue
                A=np.column_stack((profile,np.ones(profile.shape),x))
                fit,_,rank,_=np.linalg.lstsq(A[training],data[safe][training],rcond=None)
                if rank!=3 or not .5<=fit[0]<=2:
                    continue
                residual=data[safe]-A@fit
                rms=float(np.sqrt(np.mean(residual[training]**2)))
                if winner is None or rms<winner["trainingRms"]:
                    contrast_by_band={str(i):float(residual[7]-.5*(residual[7-i]+residual[7+i])) for i in (1,2)}
                    winner=dict(trainingRms=rms,heldWingRms=float(np.sqrt(np.mean(residual[remaining]**2))),
                                shiftAngstrom=shift,sigmaAngstrom=width,amplitude=float(fit[0]),
                                coreResidual=residual[core[safe]].tolist(),coreContrasts=contrast_by_band)
            if winner is None:
                raise ValueError("No fit within amplitude interval")
            best[label,variant]=winner
    return best

w=np.asarray(wave["A785"])
spectra=cubes["A785"]["bilinear"][0]
source=np.median(spectra[:,target],axis=1)
observed=np.full(w.shape,np.nan)
observed[safe]=1.06*model(w,source,w,.125,.75)+34+10*(w[safe]-w[10])/10
check=solve(w,source,w,observed)
changed=observed.copy()
changed[10]-=110000
local=solve(w,source,w,changed)
for split in splits:
    a=check[split,"shift_width"]
    b=local[split,"shift_width"]
    if abs(a["shiftAngstrom"]-.125)>1e-10 or abs(a["sigmaAngstrom"]-.75)>1e-10:
        raise ValueError("Injected shift and broadening not recovered")
    if abs(a["coreContrasts"]["2"])>1e-6 or abs(b["coreContrasts"]["2"]+110000)>1e-6:
        raise ValueError("Central injected depression did not survive")

rows=[]
pairs=(("A785","A826"),("A818","A826"),("A826","A785"),("A826","A818"),("A785","A818"))
for reference, science in pairs:
    for mode in ("bilinear","nearest"):
        lhs,left=cubes[reference][mode]
        rhs,right=cubes[science][mode]
        valid=left&right
        if int((target&valid).sum())!=25:
            raise ValueError("Invalid target support")
        for region,footprint in (("target",target),("1.5-6",(distance>=1.5)&(distance<6)),
                                 ("6-10",(distance>=6)&(distance<10))):
            mask=footprint&valid
            f=np.median(lhs[:,mask],axis=1)
            g=np.median(rhs[:,mask],axis=1)
            result=solve(np.asarray(wave[reference]),f,np.asarray(wave[science]),g)
            for split in splits:
                rows.append(dict(reference=reference,science=science,resampling=mode,region=region,
                                 pixels=int(mask.sum()),wingSplit=split,shiftOnly=result[split,"shift"],
                                 shiftAndWidth=result[split,"shift_width"]))
report=dict(schema="BKL046_30DOR_WING_FIT_BROADENING_V1",sourceSha256=pin,
            units="1e-20 erg/s/cm2/Angstrom per spatial pixel",
            shiftGridAngstrom=shifts.tolist(),sigmaGridAngstrom=widths.tolist(),
            kernelSupportAngstrom=[-3.125,3.125],
            injection=[dict(split=split,control=check[split,"shift_width"],centralDeficit=local[split,"shift_width"]) for split in splits],
            results=rows,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
