"""Empirical background diagnostic using additive WFI trace injections."""
import json
from hashlib import file_digest, sha256
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np


def measurement(stamp):
    core=stamp[9:16]
    sidebands=np.concatenate((stamp[:5],stamp[20:25]))
    sky=np.median(sidebands,axis=0)
    return float((core-sky).sum())


def threshold(values):
    med=np.median(values)
    mad=np.median(np.abs(values-med))
    return float(max(values.max(),med+5*1.4826*mad))


def inject(data, xx, yy, plan, offset, width):
    sigma_x=plan["nominalDispersionFwhmPixels"]/2.354820045
    sigma_y=width/2.354820045
    common=np.exp(-.5*((xx-offset)/sigma_x)**2-.5*(yy/sigma_y)**2)
    # Unit-normalise on a larger window before extracting the analysis portion.
    coord=np.arange(-40,41,dtype=float)
    total=(np.exp(-.5*((coord-offset)/sigma_x)**2).sum()
           *np.exp(-.5*(coord/sigma_y)**2).sum())
    basis=common/total
    return [dict(levelAdu=n,netAdu=measurement(data+n*basis),
                 saturated=bool((data+n*basis).max()>=65000)) for n in plan["levelAdu"]]


def main():
    directory, source, output=map(Path,sys.argv[1:])
    plan_raw=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_raw)
    baseline=(source/"riscontro-traccia-locale.json").read_bytes()
    if sha256(baseline).hexdigest()!=plan["baselineSha256"]:
        raise ValueError("Pinned trace baseline differs")
    inputs=json.loads((source/"riscontro-geometria-wfi.json").read_bytes())["frames"]
    pins={r["id"]:r["expandedSha256"] for r in inputs}
    shifts=[(dx,dy) for dx in (-38,0,38) for dy in (-60,-43,-26,26,43,60)]
    yy,xx=np.mgrid[-12:13,-12:13]
    results=[]
    for pose in json.loads(baseline)["poses"]:
        ident=pose["id"]
        f=source/(ident.replace(":","-")+".fits")
        with f.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=pins[ident]:
                raise ValueError("FITS differs from frozen detector image")
        measurement0,=[r for r in pose["measurements"] if r["halfWidth"]==12 and r["halfHeight"]==3]
        cx,cy=pose["xyZeroOrigin"]
        ix,iy=round(cx),round(cy)
        with fits.open(f,memmap=True,do_not_scale_image_data=True) as images:
            im=images[pose["chip"]]
            h=im.header
            stamps=[]
            for dx,dy in [(0,0)]+shifts:
                x,y=ix+dx,iy+dy
                stamp=im.data[y-12:y+13,x-12:x+13].astype(float)*h.get("BSCALE",1)+h.get("BZERO",0)
                if stamp.shape!=(25,25):
                    raise ValueError("Injection coordinates leave the detector")
                stamps.append(stamp)
        actual=np.array([measurement(arr) for arr in stamps])
        expected=np.array([measurement0["netRawAdu"]]+measurement0["offsetControlNets"])
        if not np.array_equal(actual,expected):
            raise ValueError(f"{ident}: original aperture or background differs")
        limits=[threshold(actual[1:])]+[threshold(np.delete(actual[1:],i)) for i in range(len(shifts))]
        models=[]
        for width in plan["crossDispersionFwhmPixels"]:
            for offset in plan["centroidUncertaintyAlongDispersionPixels"]:
                injections=[]
                for i,(stamp,limit) in enumerate(zip(stamps,limits)):
                    trials=inject(stamp,xx+ix-cx,yy+iy-cy,plan,offset,width)
                    if trials[0]["netAdu"]!=actual[i]:
                        raise ValueError("Zero-injection discrepancy")
                    for trial in trials:
                        trial["recovered"]=bool(not trial["saturated"] and trial["netAdu"]>limit)
                    injections.append(trials)
                rates=[]
                for i,level in enumerate(plan["levelAdu"]):
                    n=sum(row[i]["recovered"] for row in injections[1:])
                    saturated=sum(row[i]["saturated"] for row in injections[1:])
                    rates.append(dict(levelAdu=level,rawTarget=injections[0][i],
                                      controlsRecovered=n, controlsSaturated=saturated))
                accepted=[row["levelAdu"] for row in rates if row["controlsRecovered"]>=17]
                target=[row["levelAdu"] for row in rates if row["rawTarget"]["recovered"]]
                models.append(dict(crossFwhmPix=width,offsetPix=offset,levels=rates,
                                   firstAduWithAtLeast17Of18Controls=accepted[0] if accepted else None,
                                   firstAduRecoveredAtTarget=target[0] if target else None))
        results.append(dict(id=ident,detectorSha256=pins[ident],controlCount=len(shifts),
                            thresholdAtTargetAdu=limits[0],nullApertureAdu=actual[0],models=models))
    report=dict(schema="BKL046_WFI_TRACE_INJECTION_RESULT_V1",planSha256=sha256(plan_raw).hexdigest(),
                frames=results,notFluxLimit=True,lineOnlySensitivityQualified=False,
                addedShotNoise=False,spectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
