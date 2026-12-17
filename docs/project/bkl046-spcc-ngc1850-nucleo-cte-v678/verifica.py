"""Exercise the actual calwf3 Y-CTE kernel on pinned synthetic star fields."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys

ROWS = 2070
WS = 999
TABLE_SHA = "6609a45c09fcecd8760e40cbf1ba85eddbd90bd333629204187a13de85f542a3"
DLL_SHA = "0139e2275d180174e7ac3d8646264f9416656266bd04ff292c3912e075764b3b"


def checked(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return path


def tables(path):
    with fits.open(checked(path,TABLE_SHA),memmap=False) as t:
        h = t[0].header
        q = np.ascontiguousarray(t["QPROF"].data["QLEV_Q"],dtype=np.float64)
        dq = np.ascontiguousarray(t["QPROF"].data["DPDE_W"],dtype=np.float64)
        rprof, cprof = (np.ascontiguousarray(t[name].data,dtype=np.float32) for name in ("RPROF","CPROF"))
        if q.shape!=(WS,) or not np.all(np.diff(q)>=0) or dq.shape!=(WS,) or rprof.shape!=(100,WS) or cprof.shape!=rprof.shape:
            raise ValueError("Unexpected PCTETAB dimensions or order")
        if not all(np.isfinite(v).all() for v in (q,dq,rprof,cprof)) or h["PCTETLEN"]!=60:
            raise ValueError("Unexpected charge table")
        return q,dq,rprof,cprof,{key:h[key] for key in ("CTEDATE0","CTEDATE1","PCTENFOR","PCTENPAR","PCTETRSH","PCTERNOI")}


class Model:
    def __init__(self, path, calibration):
        self.dll = c.CDLL(str(checked(path,DLL_SHA)))
        f32 = np.ctypeslib.ndpointer(np.float32, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        self.undo = self.dll.sub_ctecor_v2c
        self.undo.argtypes = [c.c_int,f32,f32,c.c_int,f64,f64,f32,f32,c.c_float,c.c_float,c.c_int,c.c_int,f32]
        self.undo.restype = c.c_int
        self.forward = self.dll.sim_colreadout_l_uvis_w
        self.forward.argtypes = [f64,f64,f64,c.c_int,c.c_int,c.c_int,f64,f64,c.c_int,f32,f32,c.c_int]
        self.forward.restype = c.c_int
        self.q,self.dq,self.rprof,self.cprof,self.config = calibration

    def scale(self, mjd):
        t = self.config
        fraction = (mjd-t["CTEDATE0"])/(t["CTEDATE1"]-t["CTEDATE0"])
        return np.arange(1,ROWS+1,dtype=np.float64)*fraction/2048

    def restore(self, image, factors, readnoise):
        image = np.ascontiguousarray(image,dtype=np.float32)
        scale = np.ascontiguousarray(np.broadcast_to(factors[:,None],image.shape),dtype=np.float32).copy()
        out = np.empty_like(image)
        t = self.config
        if image.shape[0]!=ROWS or not np.isfinite(image).all() or readnoise<=0 or (factors<0).any():
            raise ValueError("Invalid kernel input")
        status = self.undo(image.shape[1],image,scale,WS,self.q,self.dq,self.rprof,self.cprof,
                           readnoise,t["PCTETRSH"],t["PCTENFOR"],t["PCTENPAR"],out)
        if status or not np.isfinite(out).all():
            raise ValueError(f"Kernel failure: {status}")
        return out

    def simulate(self, image, factors):
        out = np.empty_like(image)
        iterations=self.config["PCTENPAR"]
        for x in range(image.shape[1]):
            inp=np.ascontiguousarray(image[:,x],dtype=np.float64)
            result=np.empty_like(inp)
            for _ in range(iterations):
                status=self.forward(inp,result,factors,1,ROWS,ROWS,self.q,self.dq,iterations,
                                    self.rprof,self.cprof,WS)
                if status:
                    raise ValueError(f"Forward model failure: {status}")
                inp,result=result,inp
            out[:,x]=inp
        return out


def scene(y,sky,flux):
    ry,rx=np.mgrid[:ROWS,:11]
    rr=(ry-y)**2+(rx-5)**2
    distribution=np.exp(-rr/(2*.95**2))
    clean=np.ascontiguousarray(sky+flux*distribution/distribution.sum(),dtype=np.float32)
    return clean,rr<=9


def main(work,dll_directory):
    model=Model(dll_directory/"cte_core.dll",tables(work/"54l1347ei_cte.fits"))
    clean,_=scene(1419,1,1250)
    zero=np.zeros(ROWS,dtype=np.float64)
    no_charge=model.restore(clean,zero,model.config["PCTERNOI"])
    if not np.array_equal(clean,no_charge) or not np.array_equal(clean,model.simulate(clean,zero)):
        raise ValueError("Zero trap strength must be identity")
    results=[]
    for mjd in (55391.55,57317.65):
        factors=model.scale(mjd)
        for sky in (1,12):
            for flux in (1250,8500):
                for row in (512,1419):
                    clean,ap=scene(row,sky,flux)
                    observed=model.simulate(clean,factors)
                    corrected=model.restore(observed,factors,model.config["PCTERNOI"])
                    if not np.array_equal(corrected,model.restore(observed,factors,model.config["PCTERNOI"])):
                        raise ValueError("Non-deterministic native kernel")
                    expected=float(np.sum(clean[ap]-sky,dtype=np.float64))
                    raw=float(np.sum(observed[ap]-sky,dtype=np.float64))
                    reco=float(np.sum(corrected[ap]-sky,dtype=np.float64))
                    results.append(dict(mjd=mjd,background=sky,starElectrons=flux,rowZeroBased=row,
                                        injectedAperture=expected,forwardAperture=raw,restoredAperture=reco,
                                        apparentLossFraction=1-raw/expected,
                                        remainingLossFraction=1-reco/expected))
    if not all(row["apparentLossFraction"]>0 for row in results):
        raise ValueError("Unexpected synthetic forward direction")
    print(json.dumps(dict(schema="BKL046-WFC3-YCTE-native-synthetic-v678",
                          kernelSha=DLL_SHA,pctetabSha=TABLE_SHA,configuration=model.config,
                          zeroStrengthIdentity=True,cases=results,realImagesCorrected=False,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    main(Path(sys.argv[1]),Path(sys.argv[2]))
