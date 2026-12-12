import csv
from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io.fits import open as open_fits

    path=directory/"t30-giraffe.fits"
    pin="859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4"
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError("Archived spectrum differs")
    queries={}
    for name in ("aperture","vicinity","products"):
        raw=(directory/f"{name}.csv").read_bytes()
        rows=list(csv.DictReader(raw.decode("utf-8").splitlines()))
        queries[name]=dict(rows=len(rows),sha256=sha256(raw).hexdigest(),
                           instrumentNames=sorted({row["instrument_name"] for row in rows}))
    if queries["aperture"]["rows"]!=0 or queries["vicinity"]["rows"]>=200:
        raise ValueError("Search snapshot differs or exhausted the cutoff")

    with open_fits(path) as hd:
        ph,sh=hd[0].header,hd[1].header
        if ph["FLUXCAL"]!="UNCALIBRATED" or ph["SPECSYS"]!="HELIOCEN" or sh["TUCD1"]!="em.wl;obs.atmos":
            raise ValueError("Expected uncalibrated heliocentric air spectrum")
        spectrum=hd[1].data[0]
        wave=np.array(spectrum["WAVE"])
        value=np.array(spectrum["FLUX_REDUCED"])
        error=np.array(spectrum["ERR_REDUCED"])
        qual=np.array(spectrum["QUAL_REDUCED"])
        aperture=sh["APERTURE"]*3600
        target=SkyCoord(ph["RA"]*u.deg,ph["DEC"]*u.deg)
        metadata=dict(instrument=ph["INSTRUME"],productId="ADP.2019-01-31T23:53:46.422",
                      target=ph["OBJECT"],program=ph["PROG_ID"],wavelengthMedium="air",
                      spectralFrame=ph["SPECSYS"],fluxCalibration=ph["FLUXCAL"],apertureArcsec=aperture)
    if not (np.diff(wave)>0).all():
        raise ValueError("Nonmonotonic wavelength grid")
    center=SkyCoord(74.2*u.deg,-66.405*u.deg)
    offset=float(center.separation(target).arcsec)
    literature=SkyCoord("04h56m46.9s","-66d24m37.9s")
    lit_offset=float(center.separation(literature).arcsec)
    extraction_half_diagonal=float(np.hypot(3.,9.5)/2)
    if offset<=5+aperture/2 or lit_offset<=5+extraction_half_diagonal:
        raise ValueError("Unexpected overlap with the science aperture")

    lines={"NII6548":(654.805,(655.2,655.75)),"Halpha":(656.281,(656.65,657.25)),
           "NII6583":(658.345,(658.7,659.3))}
    eligible=np.isfinite(value)&np.isfinite(error)&(error>0)&(qual==0)

    def measure(rest,bounds):
        trial=eligible&(wave>=bounds[0])&(wave<=bounds[1])
        peak=wave[trial][np.argmax(value[trial])]
        select=eligible&(np.abs(wave-peak)>=.18)&(np.abs(wave-peak)<=.30)
        x=wave-peak
        if select.sum()<20:
            raise ValueError("Insufficient line-free continuum")
        design=np.stack([np.ones_like(x),x],axis=-1)
        coeff=np.linalg.lstsq(design[select]/error[select,None],value[select]/error[select],rcond=None)[0]
        fiber=value-design@coeff
        width=np.diff(wave,prepend=2*wave[0]-wave[1])
        rows=[]
        for half in (.07,.10,.14):
            on=np.abs(x)<=half
            if on.sum()<5 or not eligible[on].all():
                raise ValueError("Bad sample inside integration interval")
            area=float(np.sum(fiber[on]*width[on]))
            if area<=0:
                raise ValueError("Line integral nonpositive")
            rawerr=float(np.sqrt(np.sum((error[on]*width[on])**2)))
            location=float(np.sum(wave[on]*fiber[on]*width[on])/area)
            rows.append(dict(halfWindowNm=half,areaAduNm=area,measurementErrorIgnoringContinuum=rawerr,
                             lineCentroidNm=location,apparentVelocityKmPerS=float((location/rest-1)*299792.458)))
        return rows

    results={name:measure(rest,bounds) for name,(rest,bounds) in lines.items()}
    ratios=[]
    for i,half in enumerate((.07,.10,.14)):
        a,b,c=(results[name][i]["areaAduNm"] for name in ("NII6548","Halpha","NII6583"))
        ratios.append(dict(halfWindowNm=half,nii6583OverHalphaCountRatio=c/b,
                           niiDoubletOverHalphaCountRatio=(a+c)/b,nii6583Over6548CountRatio=c/a))
    report=dict(schema="BKL046_N11B_NEARBY_UVES_GIRAFFE_SPECTROSCOPIC_REFERENCE_V1",queries=queries,
                spectrumSha256=pin,spectrumMetadata=metadata,scienceCenterDegrees=[74.2,-66.405],
                giraffeOffsetArcsec=offset,publicationSlitOffsetArcsec=lit_offset,
                publicationSlitHalfDiagonalBoundArcsec=extraction_half_diagonal,matchedToScienceAperture=False,
                lineIntegrals=results,uncalibratedRatios=ratios,physicalFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()