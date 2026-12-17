"""Compare DQ-zero SMP31 wings between Mosaic II and DECam."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np


ROOT=Path(__file__).parent.parent
MOSAIC=ROOT/"BKL046-DeMCELS-SMP31-MosaicII-riferimento-20261206"
NATIVE=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
EMPIRIC=ROOT/"BKL046-DeMCELS-SMP31-PSF-empirica-20261206"
PINS={
    "mosaicReport":"e58acfde236fc37d6250a454954c2e0940647f12466eb2a1e3c68b1f4bc15097",
    "mosaicCode":"f99b02d92cba261640b98f38df7933828f83a87e86f92251ba821b0cfb93ddd6",
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "empiricalCode":"a779c92753f5c9d5a1e433e5ed18cb8e5024b6ce7a282683566c06447fb986d1",
}
ANNULI=((1.5,2.5),(2.5,3.5),(3.5,5.))


def pinned(path,sha):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=sha:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scoped(path,sha):
    context={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(pinned(path,sha),str(path),"exec"),context)
    return context


def mosaic_frame(item,verify):
    sci=pinned(MOSAIC/item["scienceImage"]["file"],item["scienceImage"]["subsetSha256"])
    dq=pinned(MOSAIC/item["dataQuality"]["file"],item["dataQuality"]["subsetSha256"])
    import io
    with fits.open(io.BytesIO(sci),memmap=False) as a,fits.open(io.BytesIO(dq),memmap=False) as b:
        h,= [h for h in a if h.header.get("NAXIS",0)==2]
        q,= [h for h in b if h.header.get("NAXIS",0)==2]
        assert h.header["BUNIT"].strip()=="counts/s" and h.data.shape==q.data.shape
        wcs,_=verify["wcs_for"](h,a)
        return np.asarray(h.data,dtype=np.float64),np.asarray(q.data),wcs,1.


def wing(source,target,support,radius,scale):
    results=[]
    for inner,outer in ANNULI:
        full=(radius>inner)&(radius<=outer)
        use=full&support
        coverage=float(use.sum()/full.sum())
        row=dict(annulusArcsec=[inner,outer],coverage=coverage,pixels=int(use.sum()))
        if coverage<.9 or use.sum()<25:
            results.append(row|{"failure":"Insufficient shared unmasked support"})
            continue
        a,b=source[use],target[use]
        sa,sb=float(a.sum()),float(b.sum())
        if min(sa,sb)<=0:
            results.append(row|{"failure":"Nonpositive net wing signal"})
            continue
        a_shape,b_shape=a/sa,b/sb
        results.append(row|dict(
            stellarScaleFixedFractionalFlux=sa*scale/sb-1,
            shapeOnlyAbsolutePixelDifference=float(np.abs(a_shape-b_shape).sum()),
            shapeOnlyRelativeRms=float(np.linalg.norm(a_shape-b_shape)/np.linalg.norm(b_shape)),
            shapeCosine=float((a@b)/(np.linalg.norm(a)*np.linalg.norm(b))),
        ))
    return results


def run():
    verify=scoped(MOSAIC/"verifica.py",PINS["mosaicCode"])
    core=scoped(NATIVE/"verifica.py",PINS["nativeCode"])
    emp=scoped(EMPIRIC/"verifica.py",PINS["empiricalCode"])
    report=json.loads(pinned(MOSAIC/"riscontro.json",PINS["mosaicReport"]))
    candidates=[d for obs in report["observations"] for d in obs["pairedDetectors"] if "exclusion" not in d]
    assert len(candidates)==2 and all(d["centerDq"]==4 for d in candidates)
    photo,psf,align,cal_code,mask=(core["program"](x) for x in
        ("photometry","psf","align","calibrationCode","mask"))
    stars=dict(cal_code["candidates"](core["read"]("catalog")[1]))
    cal=json.loads(core["read"]("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert set(stars)==train|held and not train&held
    rows={r["observation"]:r for r in json.loads(core["read"]("detectors")[1])["observations"]}
    mosaic_names=[d["scienceImage"]["file"] for d in candidates]
    names=mosaic_names+[r["observation"] for r in cal["shortExposures"]]+[core["C"]]
    frames=dict(zip(mosaic_names,candidates,strict=True))
    center=mask["SOURCE"]
    loaded,kernels,positions,stellar_audit={},{},{},{}
    for name in names:
        frame=mosaic_frame(frames[name],verify) if name in frames else photo["prepare"](core["DETECTORS"],rows[name])
        a,dq,wcs,_=frame
        selected={}
        mask_image=np.where(dq==0,a,np.nan)
        for sid,p in sorted(stars.items()):
            if sid not in train:
                continue
            try:
                fitting=psf["width"](mask_image,wcs,p,0)
                c=wcs.pixel_to_world(*fitting["centroidXY"])
                selected[sid]=emp["sample"](frame,c)
            except ValueError:
                continue
        kernel,audit=emp["kernels"](list(selected.values()))
        kernels[name]=kernel["empirical"]
        native_frame=wcs.pixel_to_world(0,0).frame
        in_frame=[(sid,pos.transform_to(native_frame)) for sid,pos in stars.items()]
        positions[name]=align["stars_measure"](frame,in_frame,photo,psf)
        for star in positions[name].values():
            if "centroid" in star:
                c=star["centroid"].icrs
                star["centroid"]=SkyCoord(ra=c.ra,dec=c.dec,frame="icrs")
        loaded[name]=frame
        stellar_audit[name]=audit|{"kernelCandidateIds":sorted(selected)}
        del mask_image

    pairs=[(mosaic_names[1],mosaic_names[0])]+[(s,t) for t in mosaic_names for s in names[2:]]
    archive=[]
    for source,target in pairs:
        row=dict(source=source,target=target,betweenInstruments=source not in mosaic_names)
        try:
            fit=align["estimate"](positions[source],positions[target],train,held)
            e,n=fit["shiftEastNorthArcsec"]
            a=emp["sample"](loaded[source],center.spherical_offsets_by(-e*u.arcsec,-n*u.arcsec))
            b=emp["sample"](loaded[target],center)
            a,va=emp["broaden"](a,kernels[target])
            b,vb=emp["broaden"](b,kernels[source])
            scale=fit["photometry"][0]["scale"]
            archive.append(row|dict(scaleStellar=scale,shiftEastNorthArcsec=[e,n],
                                    holdoutResiduals=fit["photometry"][0]["holdoutFractionalResiduals"],
                                    annuli=wing(a,b,va&vb,emp["R"],scale)))
        except ValueError as exc:
            archive.append(row|{"failure":str(exc)})
    assert len(archive)==15
    return dict(schema="BKL046_SMP31_MOSAIC_II_INDEPENDENT_WING_COMPARISON_V1",
                evidence=PINS,integratedCoreCompared=False,photometricBandpassDifferenceModeled=False,
                fieldsFitOnlyFromDisjointTrainingStars=True,nonzeroDqExcludedBeforeReciprocalConvolution=True,
                apertureCoverageThreshold=.9,sameExposureTruthAvailable=False,scientificClosure=False,
                stellarWorkingCoordinates='ICRS after measuring in each native FITS frame',
                stellarPsfAudit=stellar_audit, comparisons=archive)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

