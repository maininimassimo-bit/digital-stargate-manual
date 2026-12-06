"""Check M20 support under wider background annuli without unmasking pixels."""
import inspect
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np
from scipy.ndimage import convolve1d, maximum_filter

PINS = {
    "PIANO.md":"98cfe97ca4320da237700533499cf83536463a78ba10ca61574afb5908589875",
    "extension":"53598a2b541a4637a4bbe51b59034af17b0edb567957d56cd81ee246033c1053",
    "earlier":"7321a65014d7305ccb6fdd301f33788dbcfe2cbc48e443b2ed003eded630c9c3",
    "attribution":"e59eb117923212423f63e56d26bc6c4eb80922bfbc8bd6ebe575dda79816b3bd",
}
GEOMETRY=((12,18),(16,24))
CLEAN=0xffff^2050


def pinned(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def by_annulus(annulus):
    inner,outer=annulus
    y,x=np.mgrid[-outer:outer+1,-outer:outer+1]
    radius2=x*x+y*y
    ring=(radius2>=inner**2)&(radius2<=outer**2)
    xy=np.column_stack((x.ravel(),y.ravel()))
    guard=2

    def cut(data,dq,peak,stamp):
        x0,y0=map(int,peak)
        margin=outer+guard
        if not (margin<=x0<data.shape[1]-margin and margin<=y0<data.shape[0]-margin):
            return None
        image,mask=stamp(data,peak,margin),stamp(dq,peak,margin)
        finite=np.isfinite(image)
        bad=maximum_filter(~finite | ((mask & CLEAN)!=0),size=2*guard+1)
        sky=maximum_filter(~finite | (mask!=0),size=2*guard+1)
        flags=np.where(bad,1,np.where(sky,2,0)).astype(np.uint16)
        return np.where(finite,image,0),flags[guard:-guard,guard:-guard]

    def moment(im,scale,support,radius,positive):
        use=radius2<=radius**2
        flux=(im-np.median(im[support]))[use]
        if positive:
            flux=np.maximum(flux,0)
        total=flux.sum()
        if total<=0 or not np.isfinite(total):
            return None
        samples=xy[use.ravel()]
        center=(flux@samples)/total
        shifted=samples-center
        covariance=(shifted.T*flux)@shifted/total*scale**2
        eigenvalues=np.linalg.eigvalsh(covariance)
        if not np.all(np.isfinite(eigenvalues)) or eigenvalues[0]<=0:
            return None
        return {"varianceArcsec2":float(eigenvalues.mean())}

    def extended(engine,kernel):
        def filtered(image,variance):
            assert 0<=variance<2
            weights=kernel(np.sqrt(variance),guard)
            cells=convolve1d(convolve1d(image,weights,axis=0),weights,axis=1)
            return cells[guard:-guard,guard:-guard]
        code=inspect.getsource(engine["experiment"])
        marker="assert max(max(v) for v in variances) < 1"
        assert code.count(marker)==1
        scope=dict(engine["experiment"].__globals__,filtered=filtered,cut=cut,ring=ring)
        exec(compile(code.replace(marker,marker[:-1]+"2"),"annulus-experiment","exec"),scope)

        def wrap(records, _original_moments):
            trial=scope["experiment"](records,moment)
            def compare(left,right,stars,prior,core,aperture):
                measure=aperture["paired_apertures"]
                ap=dict(aperture,paired_apertures=lambda *args:measure(*args,annulus=annulus,minimum=.75))
                return trial(left,right,stars,prior,core,ap)
            return compare
        return wrap

    return extended,int(np.count_nonzero(ring))


def main(root,folder,output):
    pinned(folder/"PIANO.md",PINS["PIANO.md"])
    parent=root/"BKL046-MARS-ZTF-M20-kernel-esteso-20261206"
    old=json.loads(pinned(parent/"riscontro.json",PINS["earlier"]).read_bytes())
    masks=json.loads(pinned(root/"BKL046-MARS-ZTF-M20-flag-supporto-20261206"/"riscontro.json",PINS["attribution"]).read_bytes())
    for prior,attrib in zip(old["pairs"],masks["pairs"],strict=True):
        assert prior["referenceIds"]==attrib["referenceIds"] and prior["pixelOverlap"]==attrib["pixelOverlap"]
    paths=[]
    with tempfile.TemporaryDirectory(prefix="m20-annuli-") as work:
        for i,annulus in enumerate(GEOMETRY):
            extension=runpy.run_path(str(pinned(parent/"collauda.py",PINS["extension"])))
            factory,count=by_annulus(annulus)
            extension["main"].__globals__["extended_experiment"]=factory
            adjusted_folder=Path(work)/str(i)
            adjusted_folder.mkdir()
            (adjusted_folder/"PIANO.md").write_bytes((parent/"PIANO.md").read_bytes())
            dest=adjusted_folder/"evidence.json"
            extension["main"](root,adjusted_folder,dest)
            evidence=json.loads(dest.read_bytes())
            for earlier,new in zip(old["pairs"],evidence["pairs"],strict=True):
                assert earlier["referenceIds"]==new["referenceIds"] and earlier["pixelOverlap"]==new["pixelOverlap"]
                assert earlier["wideFootprint"]["pairedStars"]==new["wideFootprint"]["pairedStars"]
            paths.append({"annulusPixels":annulus,"annulusPixelsTotal":count,"pairs":evidence["pairs"]})
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_ANNULUS_SENSITIVITY_V1","sourcePins":PINS,
                   "baselineAnnulusPixels":[8,12],"minimumSkyFraction":.75,"kernelGuardPixels":2,
                   "baselinePairs":old["pairs"],"variants":paths,"originalMaskFlagsRetained":True,
                   "newExposures":False,"nativePixInsightExecution":False},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
