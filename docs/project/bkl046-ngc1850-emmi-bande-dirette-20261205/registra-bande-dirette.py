"""Register the new direct H-alpha and I EMMI images, excluding dispersed frames."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
import numpy as np
from unlzw3 import unlzw


def main():
    directory, astrometry, output = map(Path,sys.argv[1:])
    sys.path.insert(0,str(astrometry))
    from registra import detections, propagate, read_gaia, solve

    coverage=json.loads((directory/"riscontro-bande-dirette.json").read_bytes())
    plan=json.loads((astrometry/"piano.json").read_bytes())
    center=SkyCoord(*plan["pointReference"],unit="deg")
    cats=read_gaia(astrometry/"gaia.csv")
    targets=read_gaia(astrometry/"gaia-sorgente-617.csv")
    catalog=[r for r in cats if r["source_id"]!=plan["targetGaia"] and r["duplicated_source"]=="0"
             and float(r["ruwe"])<1.6 and all(np.isfinite(float(r[k])) for k in ("pmra","pmdec"))][:1200]
    ids=np.array([int(r["source_id"]) for r in catalog],dtype=np.int64)
    results=[]
    for row in coverage["frames"]:
        ident=row["id"]
        optics=row["optics"]
        wire=(directory/(ident.replace(":","-")+".fits.Z")).read_bytes()
        if sha256(wire).hexdigest()!=row["wireSha256"]:
            raise ValueError(f"{ident}: FITS digest differs")
        if optics["ESO INS OPTI-9 TYPE"]!="FREE" or optics["ESO INS OPTI-3 TYPE"]!="FREE":
            with fits.open(BytesIO(unlzw(wire))) as fs:
                hdr=fs[0].header
                slits=[i for i in range(1,151) if f"ESO INS OPTI-3 X{i}" in hdr and f"ESO INS OPTI-3 Y{i}" in hdr]
            results.append(dict(id=ident,eligibleForImagingAstrometry=False,reason="MASK_OR_DISPERSION",
                listedSlitCentres=len(slits),optics=optics))
            continue
        with fits.open(BytesIO(unlzw(wire))) as fs:
            data=fs[0].data
            points=detections(data)
        year=Time(ident.removeprefix("ONTT."),format="isot",scale="utc").jyear
        xy=propagate(catalog,center,year)
        record=dict(id=ident,detectedStars=len(points),eligibleForImagingAstrometry=True,optics=optics)
        try:
            t, train, _, check, validation_ids, unused=solve(points,xy,ids,plan["historicalScaleArcsecPerUnbinnedPixel"])
            a,b=t
            sv=np.linalg.svd(a,compute_uv=False)
            check_rows=[dict(id=str(validation_ids[j]),pixel=points[unused[i]].tolist(),residualArcsec=res)
                        for i,j,res in check]
            r=[item["residualArcsec"] for item in check_rows]
            accepted=(len(r)>=plan["requiresAtLeastIndependentValidationStars"]
                      and max(r)<=plan["maxValidationResidualArcsec"]
                      and np.median(r)<=plan["medianValidationResidualMaxArcsec"]
                      and sv.min()/sv.max()>=plan["jacobianRelativeScaleLimits"][0])
            tgt=propagate(targets,center,year)[0]
            target_px=(tgt-b)@np.linalg.inv(a)
            residual=np.linalg.norm(points@a+b-tgt,axis=1)
            nearest=int(np.argmin(residual))
            record.update(accepted=bool(accepted),scaleArcsecPerPixel=sv.tolist(),trainingMatches=len(train),
                          validation=check_rows,source617PixelZeroOrigin=target_px.tolist(),
                          nearestCentroidPixel=points[nearest].tolist(),
                          nearestCentroidDistanceArcsec=float(residual[nearest]))
        except ValueError as exc:
            record.update(accepted=False,error=str(exc))
        results.append(record)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_NGC1850_EMMI_DIRECT_BANDS_ASTROMETRY_V1",frames=results,
                       calibratedFlux=False,spectrumExtracted=False),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
