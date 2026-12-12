"""Apply archived empirical broadening kernels to the actual saturated SMP31 pixels."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np
from scipy.signal import fftconvolve


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SPATIAL = ROOT / "BKL046-DeMCELS-SMP31-recupero-residui-spaziali-20261206"
FITTED = ROOT / "BKL046-DeMCELS-SMP31-kernel-empirico-riempimento-20261206"
PINS = {
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "spatialCode":"c7b3240beb3dd49e0650aa86f6f8cf612dea4589611e799ba6bd682f71a204ef",
    "spatialReport":"0a20be95d647776ed590c8b53dcf6d67360721ef592c31a55a1502467b8bf3c3",
    "kernelReport":"88cce486779a80e023889da2f95baF540B3D2E50056ECCB7C85218EDD58ADED2".lower(),
}
MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'
HOOK = """            observe(name, short, src, target, aligned_sky, mask_core, scale, diff,
                    common_cov-targetwidth, proxy_value, support, restored["intensity"],
                    wing["broaden"], g["kernel"], mask["project_template"], mask["SOURCE"])
"""
METRICS = ("signedFluxDifference","summedAbsolutePixelDifference","centroidOffsetMagnitudeArcsec")


def read(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scope(path,source):
    out={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(source,str(path),"exec"),out)
    return out


def map_kernel(kernel,wcs,point,step):
    ny,nx=kernel.shape
    if ny%2!=1 or nx%2!=1 or np.any(kernel<0) or not np.isclose(kernel.sum(),1,atol=1e-12):
        raise ValueError("Invalid kernel for remapping")
    gx,gy=np.meshgrid(np.arange(nx)-nx//2,np.arange(ny)-ny//2)
    where=point.spherical_offsets_by(step*gx*u.arcsec,step*gy*u.arcsec)
    x,y=wcs.world_to_pixel(where)
    x0,y0=wcs.world_to_pixel(point)
    x,y=x-x0,y-y0
    x[ny//2,nx//2]=0.
    y[ny//2,nx//2]=0.
    size=int(np.ceil(max(np.max(np.abs(x)),np.max(np.abs(y)))))+1
    mapped=np.zeros((2*size+1,2*size+1))
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    fx,fy=x-ix,y-iy
    for dx,wx in ((0,1-fx),(1,fx)):
        for dy,wy in ((0,1-fy),(1,fy)):
            np.add.at(mapped,(iy+size+dy,ix+size+dx),kernel*wx*wy)
    assert abs(mapped.sum()-1)<1e-12 and np.all(mapped>=0)
    mx,my=np.meshgrid(np.arange(-size,size+1),np.arange(-size,size+1))
    expected=np.array([(kernel*x).sum(),(kernel*y).sum()])
    centroid=np.array([(mapped*mx).sum(),(mapped*my).sum()])
    assert np.linalg.norm(centroid-expected)<1e-12
    return mapped, centroid.tolist()


def convolve(stamp,kernel):
    support=fftconvolve(stamp["valid"].astype(float),kernel,mode="same")
    values=fftconvolve(np.where(stamp["valid"],stamp["intensity"],0),kernel,mode="same")
    good=support>=.995
    return stamp | {"intensity":np.divide(values,support,out=np.zeros_like(values),where=good),"valid":good}


def run():
    native_path=NATIVE / "verifica.py"
    source=read(native_path,"nativeCode").decode("utf-8")
    oracle=json.loads(read(SPATIAL / "riscontro.json","spatialReport"))
    records=json.loads(read(FITTED / "riscontro.json","kernelReport"))
    lookup={(r["long"],r["short"]):r for r in records["cases"]}
    previous={(r["long"],r["short"]):r for r in oracle["cases"]}
    assert len(lookup)==17 and lookup.keys()==previous.keys()
    step=records["tangentStepArcsec"]
    spatial=SPATIAL / "verifica.py"
    metrics=scope(spatial,read(spatial,"spatialCode"))["spatial"]
    assert source.count(MARKER)==1
    context=scope(native_path,source.replace(MARKER,HOOK+MARKER))
    attempts=[]

    def observe(long,short,src,target,aligned_sky,mask,scale,diff,cov,proxy,support,legacy,broaden,gaussian,project,point):
        record=lookup[long,short]
        assert abs(scale-record["stellarScale"])<1e-12
        unit,centroid=map_kernel(np.ones((1,1)),src["wcs"],point,step)
        assert np.count_nonzero(unit)==1 and unit[1,1]==1 and centroid==[0,0]
        kernels={"remappedGaussian":gaussian(diff/step**2),
                 "remappedEmpirical":np.asarray(record["normalizedEmpiricalKernel"])}
        results={"legacyGaussian":legacy}
        common=support.copy()
        geometry={}
        for tag,k in kernels.items():
            n,center=map_kernel(k,src["wcs"],point,step)
            widened=convolve(src,n)
            tpl,available=project(target | {"sky":aligned_sky},widened)
            fill=mask&available
            valid=target["valid"]|fill
            fit_data=np.where(target["valid"],target["intensity"],np.where(fill,tpl*scale,0))
            assert np.array_equal(fit_data[target["valid"]],target["intensity"][target["valid"]])
            restored,_=broaden(target | {"valid":valid,"intensity":fit_data},cov,gaussian,point)
            results[tag]=restored["intensity"]
            common &= restored["valid"]
            geometry[tag]=dict(mappedCentroidPixels=center,newFilledPixels=int(fill.sum()),
                               mappedKernelShape=list(n.shape))
        observations={tag:metrics(target,array,proxy,common,point) for tag,array in results.items()}
        for old,row in zip(previous[long,short]["radii"],observations["legacyGaussian"],strict=True):
            for m in METRICS+("supportFraction",):
                assert abs(old[m]-row[m])<1e-12
        attempts.append(dict(long=long,short=short,remap=geometry,metrics=observations))

    context["observe"]=observe
    assert len(context["run"]()["cases"])==len(attempts)==17
    summary={}
    for i,ap in enumerate((1.5,2.5,3.5)):
        summary[str(ap)]={}
        for tag in ("legacyGaussian","remappedGaussian","remappedEmpirical"):
            rows=[p["metrics"][tag][i] for p in attempts]
            reference=[p["metrics"]["remappedGaussian"][i] for p in attempts]
            absolute=[r["summedAbsolutePixelDifference"] for r in rows]
            flux=[abs(r["signedFluxDifference"]) for r in rows]
            delta=[a-b["summedAbsolutePixelDifference"] for a,b in zip(absolute,reference,strict=True)]
            summary[str(ap)][tag]=dict(
                total=len(rows),withinFivePercentIntegrated=sum(f<=.05 for f in flux),
                withinFivePercentAbsoluteSpatial=sum(x<=.05 for x in absolute),
                medianAbsoluteIntegrated=float(np.median(flux)),medianAbsoluteSpatial=float(np.median(absolute)),
                absoluteSpatialImprovesAgainstRemappedGaussian=sum(d<0 for d in delta),
                medianPairedAbsoluteSpatialDifferenceAgainstRemappedGaussian=float(np.median(delta)),
            )
    return dict(schema="BKL046_SMP31_EMPIRICAL_DQ_FILL_V1",evidence=PINS,
                originalIntegratedAndSpatialMeasurementsReproduced=51,
                nonnegativeMassAndCentroidConservingRemapVerified=True, kernelsSelectedOnNebula=False,
                finalComparisonGaussianAndReferenceUnchanged=True,
                retainedLegacyGaussianAsAdditionalSamplingControl=True,
                preservedAllObservedDQZeroPixels=True, independentSameExposureTruthAvailable=False,
                scientificClosure=False,summary=summary,cases=attempts)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

