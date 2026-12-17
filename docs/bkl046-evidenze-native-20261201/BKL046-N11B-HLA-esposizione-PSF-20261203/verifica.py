from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return json.loads(raw)


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io.fits import open as open_fits

    records=load(archive/"BKL046-N11B-ACS-PSF-DQ-20261203"/"riscontro-contesto.json",
                 "b4e798c07241ad9d6b98908e89528e87f1cb8a894d88d3d985f6cbd2f6ec6e52")
    stars=load(archive/"BKL046-N11B-FLC-PAM-diffuso-stelle-20261203"/"riscontro-stelle.json",
               "8b5f9149978f642fc0d2763937b6e226c7063e499d0a4880ffd5d2c318124dfe")
    hla=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    manifest=load(hla/"acquisizione.json","1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405")
    inputs={p["name"]:p for p in manifest}
    candidates=[record for record in records["rows"] if record["mosaic"].endswith(("_f658n.fits","_f660n.fits"))]
    if len(candidates)!=12:
        raise ValueError("Unexpected source list")
    yy,xx=np.mgrid[-11:12,-11:12]
    base=np.hypot(xx,yy)
    outer=(base>=6)&(base<=10)
    plane=np.stack([np.ones_like(xx),xx,yy],axis=-1)
    bins=(2.,3.,5.)
    grid=(np.arange(32)+.5)/32-.5
    gy,gx=np.meshgrid(grid,grid)
    rows=[]
    for name in sorted({record["mosaic"] for record in candidates}):
        p=hla/name
        expected=inputs[name]
        with p.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if p.stat().st_size!=expected["bytes"] or digest!=expected["sha256"]:
            raise ValueError(f"Mosaic differs: {name}")
        with open_fits(p,memmap=True) as hd:
            ph=hd[0].header
            flam=float(hd["SCI"].header["PHOTFLAM"])
            visit,band=name.split("_")[2],Path(name).stem.split("_")[-1]
            for record in candidates:
                if record["mosaic"]!=name:
                    continue
                x,y=record["centerPixel"]
                index=(slice(y-11,y+12),slice(x-11,x+12))
                image=np.asarray(hd["SCI"].section[index],dtype=float)
                weight=np.asarray(hd["WHT"].section[index],dtype=float)
                exposure=np.asarray(hd["EXP"].section[index],dtype=float)
                context=np.asarray(hd["CTX"].section[index])
                if image.shape!=xx.shape or not np.isfinite(image).all() or not (weight[base<=10]>0).all():
                    raise ValueError("Insufficient supported science stamp")
                if int(context[11,11])!=record["contextBits"] or float(exposure[11,11])!=record["centralExposureSeconds"]:
                    raise ValueError("Original HLA context differs")
                fit=plane[outer]
                values=image[outer]
                err=values-fit@np.linalg.lstsq(fit,values,rcond=None)[0]
                med=np.median(err)
                sigma=1.4826*np.median(np.abs(err-med))
                good=np.abs(err-med)<=3*sigma if sigma>0 else np.ones(len(err),dtype=bool)
                if good.sum()<30:
                    raise ValueError("Insufficient background")
                signal=image-plane@np.linalg.lstsq(fit[good],values[good],rcond=None)[0]
                inner=np.where(base<=2.75,np.maximum(signal,0),0)
                if inner.sum()<=0:
                    raise ValueError("Nonpositive core")
                cx=float(np.sum(inner*xx)/inner.sum())
                cy=float(np.sum(inner*yy)/inner.sum())
                if np.hypot(cx,cy)>1.7:
                    raise ValueError("Recentered source exceeds bound")
                distance=(xx[:,:,None]-cx+gx.ravel())**2+(yy[:,:,None]-cy+gy.ravel())**2
                typical=float(np.median(exposure[outer]))
                if typical<=0:
                    raise ValueError("Invalid local EXP reference")
                sub=exposure/typical
                apertures=[]
                for radius in bins:
                    fraction=(distance<=radius*radius).mean(axis=-1)
                    total=float(np.sum(signal*fraction))
                    if total<=0:
                        raise ValueError("Nonpositive integrated source")
                    relative=float(np.sum(sub*fraction)/np.sum(fraction))
                    attenuated=float(np.sum(fraction*(sub<.75))/np.sum(fraction))
                    apertures.append(dict(radiusPixels=radius,fluxDensity=total*flam,meanRelativeExposure=relative,
                                          fractionUnder75PercentLocalExposure=attenuated))
                rows.append(dict(sourceId=record["sourceId"],visit=visit,filter=band,
                                 medianOuterExposureSeconds=typical,headerExposureSeconds=float(ph["EXPTIME"]),
                                 centralRelativeExposure=float(exposure[11,11]/typical),apertures=apertures))
    pairs=[]
    for reference in stars["pairs"]:
        source,band=reference["sourceId"],reference["filter"]
        selected={row["visit"]:row for row in rows if row["sourceId"]==source and row["filter"]==band}
        if set(selected)!={"01","02"}:
            raise ValueError("Source measurement missing")
        values=[]
        for first,second in zip(selected["01"]["apertures"],selected["02"]["apertures"],strict=True):
            values.append(dict(radiusPixels=first["radiusPixels"],stellarRatio=second["fluxDensity"]/first["fluxDensity"],
                               exposureRatio=second["meanRelativeExposure"]/first["meanRelativeExposure"],
                               visit02AreaUnder75Percent=second["fractionUnder75PercentLocalExposure"]))
        pairs.append(dict(sourceId=source,filter=band,newFLCUsingPamRatio=reference["modes"]["plane"]["detectorRatio"],
                         priorLocalHLARatio=reference["modes"]["plane"]["hlaRatio"],radii=values))
    result=dict(schema="BKL046_N11B_HLA_PSF_EFFECTIVE_EXPOSURE_V1",rows=rows,pairs=pairs,
                exposureMapUsedAsDiagnosticOnly=True,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()