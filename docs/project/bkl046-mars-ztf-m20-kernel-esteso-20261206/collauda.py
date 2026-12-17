"""Apply the predeclared radius-two variance control to the same M20 exposures."""
import inspect
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace

from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import convolve1d, maximum_filter

PINS = {
    "PIANO.md":"b334b44d24159a7a7fb2afd23fcb47402e5d9c946e1d6d387bfcdfca80147d4a",
    "misura.py":"571d9f5eab51f064b4ca17364a1cca1511c71bece463496fb997b7157b8b4722",
    "riscontro.json":"279331b0f3d271ad9eb5a8d2ec51d94fc10eeffb9c653868155792d621fd66a5",
    "confronta-kernel.py":"8bbc286417f6dee6f5b27e2c7dcb15fd016aea71f0ad8031a55fa76d37e4869a",
    "collauda-flusso.py":"3e3bfb99473ad30aa86118fcaa3e6c8447e39518cbf49592b9f984657449362e",
}
CLEAN = np.uint16(0xffff ^ 2050)
GUARD = 2


def check(path,digest):
    assert sha256(path.read_bytes()).hexdigest() == digest, path
    return path


def cut(data, dq, peak, stamp):
    x,y=map(int,peak)
    margin=12+GUARD
    if not (margin <= x < data.shape[1]-margin and margin <= y < data.shape[0]-margin):
        return None
    image,mask=stamp(data,peak,margin),stamp(dq,peak,margin)
    finite=np.isfinite(image)
    bad=maximum_filter(~finite | ((mask & CLEAN)!=0),size=2*GUARD+1)
    sky=maximum_filter(~finite | (mask!=0),size=2*GUARD+1)
    flags=np.where(bad,1,np.where(sky,2,0)).astype(np.uint16)
    return np.where(finite,image,0),flags[GUARD:-GUARD,GUARD:-GUARD]


def extended_experiment(engine,kernel):
    code=inspect.getsource(engine["experiment"])
    marker="assert max(max(v) for v in variances) < 1"
    assert code.count(marker)==1

    def filtered(image,variance):
        assert 0<=variance<2
        if variance==0:
            return image[GUARD:-GUARD,GUARD:-GUARD]
        weights=kernel(np.sqrt(variance),GUARD)
        cells=convolve1d(convolve1d(image,weights,axis=0),weights,axis=1)
        return cells[GUARD:-GUARD,GUARD:-GUARD]

    scope=dict(engine["experiment"].__globals__,filtered=filtered,cut=cut)
    exec(compile(code.replace(marker,marker[:-1]+"2"),"extended-experiment","exec"),scope)
    return scope["experiment"]


def main(root,folder,output):
    check(folder/"PIANO.md",PINS["PIANO.md"])
    parent=root/"BKL046-MARS-ZTF-M20-copertura-1800-20261206"
    old=json.loads(check(parent/"riscontro.json",PINS["riscontro.json"]).read_bytes())
    original=runpy.run_path(str(check(parent/"misura.py",PINS["misura.py"])))
    kernel=runpy.run_path(str(check(root/"BKL046-MARS-ZTF-kernel-varianza-discreta-20261206"/"confronta-kernel.py",
                                  PINS["confronta-kernel.py"])))["kernel"]
    shape=runpy.run_path(str(check(root/"BKL046-MARS-ZTF-kernel-empirico-20261206"/"collauda-flusso.py",
                                 PINS["collauda-flusso.py"])))
    rerun=extended_experiment(shape,kernel)
    expected={tuple(p["referenceIds"]):p["wideFootprint"] for p in old["pairs"]}

    def replacement(engine, ids, left, right, catalogue, geometry, core, aperture, moment, shape):
        stars,prior,rejected=engine["baseline"](left,right,catalogue,geometry,core,aperture)
        record=expected[tuple(ids)]
        assert len(stars)==record["pairedStars"] and rejected==record["baselineExclusions"]
        derivation=moment["compare"](left,right,stars,prior,core,aperture)
        assert derivation==record["empiricalMoments"]
        grouped=[[r["moments"]["radius6Signed"][1]["varianceArcsec2"]-r["moments"]["radius6Signed"][0]["varianceArcsec2"]
                  for r in derivation["stars"] if sum(r["sector"])%2==g and "radius6Signed" in r["moments"]]
                 for g in (0,1)]
        out={"referenceIds":ids,"pairedStars":len(stars),"compactKernelState":record["state"]}
        if min(map(len,grouped))<5:
            return dict(out,state="INSUFFICIENT_MOMENT_TRAINING")
        scales=[float(np.sqrt(np.prod(proj_plane_pixel_scales(z[2]))))*3600 for z in (left,right)]
        variances=[derivation["headerVarianceChangeArcsec2"], *(float(np.median(v)) for v in grouped)]
        if any(max(0,d)/scales[0]**2>=2 or max(0,-d)/scales[1]**2>=2 for d in variances):
            return dict(out,state="OUTSIDE_RADIUS_TWO_DOMAIN",requestedMomentVariancesArcsec2=variances)
        fn=rerun({right[-1]["FILENAME"]:derivation},moment["moments"])
        results=fn(left,right,stars,prior,core,aperture)
        state="COMPLETE" if all(f["statistics"] for f in results["folds"]) else "INSUFFICIENT_SHARED_PHOTOMETRIC_SUPPORT"
        return dict(out,state=state,comparison=results)

    def adapted_loader(path):
        reader=runpy.run_path(path)
        if Path(path).name=="misura-coppie.py":
            reader["measure_pair"]=lambda *args:replacement(reader,*args)
        return reader

    original["run"].__globals__["runpy"]=SimpleNamespace(run_path=adapted_loader)
    with tempfile.TemporaryDirectory(prefix="ztf-m20-radius2-") as work:
        staging=Path(work)/"stage.json"
        original["run"](root,parent,staging)
        result=json.loads(staging.read_bytes())
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_RADIUS_TWO_KERNEL_CONTROL_V1","sourcePins":PINS,
                   "kernelRadiusPixels":2,"guardRadiusPixels":2,"varianceUpperBoundPixel2Exclusive":2,
                   "nativePixInsightExecution":False,"independentNewExposures":False,"pairs":result["pairs"]},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
