import contextlib,io,json,runpy,sys
from pathlib import Path
import numpy as np
from astropy.io import fits
p=Path(sys.argv[1])
s=p/'ricentra.py'
source=s.read_text(encoding="utf-8").replace("core=np.abs(offsets)<=3","core=np.abs(offsets)<=4").replace("if abs(shift)>2:","if abs(shift)>3:")
source=source.replace("orderedFiberIds=ids_kept,values=", "orderedFiberIds=ids_kept,rawValues=a.tolist(),values=")
m={"__name__":"inspect"}
exec(compile(source,str(s),"exec"),m)
out=io.StringIO()
class Output:
    def open(self,*a,**k): return contextlib.nullcontext(out)
m["main"](p,p/"riscontro.csv",Output())
previous=json.loads(out.getvalue())
names=("ha","nii6583","nii6548")
laboratory=(6562.85,6583.45,6548.05)
with fits.open(p/'dap-mirror.fits',memmap=True) as hdus:
    table=hdus["PM_ELINES"].data
    velocities={name:{int(row["id"].split(".")[1]):float(row["vel"]) for row in table[
                       (table["model"]=="eline")&np.isclose(table["wl"],wl,atol=.01,rtol=0)]}
                for name,wl in zip(names,laboratory,strict=True)}
measure=runpy.run_path(str(p/"misura.py"))["local"]
before=dict(zip(previous["orderedFiberIds"],previous["rawValues"],strict=True))
rows=[]
with np.load(p/"diretto.npz",allow_pickle=False) as data:
    wave=data["wave"]
    for k,f,i,m in zip(data["fiber"],data["flux"],data["ivar"],data["mask"],strict=True):
        if k not in before: continue
        v=[velocities[name][k] for name in names]
        centers=[wl*(1+vel/299792.458) for wl,vel in zip(laboratory,v,strict=True)]
        static=[measure(wave,f,i,m,x,2.5) for x in laboratory]
        dynamic=[measure(wave,f,i,m,x,2.5) for x in centers]
        if not all(q is not None and q["snrDiagonal"]>=10 for q in static+dynamic): continue
        h=before[k]
        rows.append([v[0],(6564.61+h[0])-centers[0],h[1],h[2],h[3],
                     static[1]["flux"]/static[0]["flux"],dynamic[1]["flux"]/dynamic[0]["flux"]])
a=np.array(rows)
q=lambda v: np.quantile(v,[.1,.5,.9]).tolist()
print(json.dumps({"fiberCount":len(a),"dapHaVelocityKmS":q(a[:,0]),"centroidMinusAirPlusDapVelocity_A":q(a[:,1]),
                  "ratiosMedian":dict(zip(("dap","staticVacuum","haRecentered","staticAir","airPlusDapVelocity"),
                                          np.median(a[:,2:],axis=0).tolist(),strict=True)),
                  "absResidualMedian":dict(zip(("staticVacuum","haRecentered","staticAir","airPlusDapVelocity"),
                                            np.median(np.abs(a[:,3:]-a[:,[2]]),axis=0).tolist(),strict=True)),
                  "sameExposure":True,"absoluteWavelengthConventionProven":False}))
