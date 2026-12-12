from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
import json
import sys


RISK_REPORT = "b2afc7e23f2a8b703b809edf792b284db94a0c2269967d4ec490c22a5262001a"
ORIGINAL = "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1"
NAMES = {
    "gradientOnly": "Orion-DECam-r-gradiente-noto.fits",
    "gradientAndSources": "Orion-DECam-r-gradiente-e-sorgenti-note.fits",
}


def main():
    directory, packages, archive, mode = sys.argv[1:]
    directory, packages, archive = map(Path,(directory,packages,archive))
    if mode not in ("generate","verify","regenerate"):
        raise ValueError("Expected generate, verify or regenerate")
    sys.path.insert(0,str(packages))
    from astropy.io import fits
    from astropy.wcs import WCS
    import numpy as np

    previous = archive/"BKL046-MARS-DECam-verifica-modello-iniezioni-20261203"/"riscontro.json"
    frozen = archive/"BKL046-MARS-DECam-ingressi-piano-20261203"/"Orion-DECam-r-pilot-epoca.fits"

    def digest(path):
        with path.open("rb") as stream:
            return file_digest(stream,"sha256").hexdigest()

    if digest(frozen)!=ORIGINAL or digest(previous)!=RISK_REPORT:
        raise ValueError("Frozen experiment input changed")
    inputs=json.loads(previous.read_bytes())
    if inputs["fitsSha256"]!=ORIGINAL:
        raise ValueError("Frozen injection source binding differs")
    with fits.open(frozen,memmap=True) as hd:
        if len(hd)!=1 or hd[0].verify_checksum()!=1 or hd[0].verify_datasum()!=1:
            raise ValueError("FITS source checksum")
        header=hd[0].header.copy()
        original=hd[0].data.astype(np.float64)
    if original.shape!=(4094,2046) or not np.isfinite(original).all():
        raise ValueError("Unexpected baseline geometry")

    h,w=original.shape
    x=np.arange(w)[None,:]/(w-1)-.5
    y=np.arange(h)[:,None]/(h-1)-.5
    spec=inputs["gradient"]
    gradient=spec["xCoefficient"]*x+spec["yCoefficient"]*y+spec["bowlCoefficient"]*(x*x+y*y)
    sample_x,sample_y=np.meshgrid(np.linspace(0,w-1,33),np.linspace(0,h-1,33))
    baseline_wcs=WCS(header).celestial
    baseline_grid=baseline_wcs.pixel_to_world(sample_x,sample_y)
    if not baseline_wcs.has_celestial:
        raise ValueError("Missing baseline WCS")
    variants={}
    for arm,name in NAMES.items():
        expectation=original+gradient
        probe_errors=[]
        if arm=="gradientAndSources":
            for probe in inputs["probes"]:
                x0,y0,sigma=probe["x"],probe["y"],probe["sigmaPixels"]
                radius=3*sigma
                if not (radius<=x0<w-radius and radius<=y0<h-radius):
                    raise ValueError("Probe outside valid support")
                yy,xx=np.mgrid[-radius:radius+1,-radius:radius+1]
                expectation[y0-radius:y0+radius+1,x0-radius:x0+radius+1]+=(
                    probe["amplitude"]*np.exp(-(xx*xx+yy*yy)/(2*sigma*sigma)))
                observed=float(np.float32(expectation[y0,x0]))-np.float32(original[y0,x0]+gradient[y0,x0])
                probe_errors.append(float(abs(observed-probe["amplitude"])))
        payload=expectation.astype(np.float32)
        path=directory/name
        if mode in ("generate","regenerate"):
            image=fits.PrimaryHDU(payload,header=header.copy())
            image.header.remove("CHECKSUM",ignore_missing=True)
            image.header.remove("DATASUM",ignore_missing=True)
            image.header.add_history("BKL-046 synthetic differential test; do not treat as observed data.")
            image.header.add_history(f"Synthetic arm: {arm}; input SHA-256 in the experiment manifest.")
            image.add_checksum(when="BKL046 deterministic generation")
            if mode=="generate":
                image.writeto(path,overwrite=False,output_verify="exception")
            else:
                regenerated=BytesIO()
                image.writeto(regenerated,output_verify="exception")
                if sha256(regenerated.getbuffer()).hexdigest()!=digest(path):
                    raise ValueError("Regenerated FITS bytes differ")
        with fits.open(path,memmap=True) as hd:
            product=hd[0]
            if (len(hd)!=1 or product.verify_checksum()!=1 or product.verify_datasum()!=1
                    or product.header["BITPIX"]!=-32 or not np.array_equal(product.data,payload)):
                raise ValueError("Derived FITS does not match the analytic Float32 fixture")
            for key in ("DATE-OBS","TIMESYS","MJD-OBS","EXPTIME","FILTER","CCDNUM","DETPOS"):
                if key not in header or product.header.get(key)!=header[key]:
                    raise ValueError("FITS observation metadata changed")
            actual_wcs=WCS(product.header).celestial
            separation=baseline_grid.separation(actual_wcs.pixel_to_world(sample_x,sample_y)).arcsec
            if not np.isfinite(separation).all() or np.max(separation)>1e-8:
                raise ValueError("FITS WCS alignment changed")
            error=float(np.max(np.abs(product.data.astype(np.float64)-expectation)))
            variants[arm]=dict(name=name,sha256=digest(path),bytes=path.stat().st_size,
                samples=int(payload.size),negativeSamples=int(np.count_nonzero(product.data<0)),
                wcsGridPoints=int(separation.size),wcsMaximumOffsetArcsec=float(np.max(separation)),
                maximumFloat32QuantizationError=error,probeCenterQuantizationError=probe_errors)
        del payload,expectation

    result=dict(schema="BKL046_DECAM_MGC_DIFFERENTIAL_INJECTION_INPUTS_V1",
                original=dict(name=frozen.name,sha256=ORIGINAL,bytes=frozen.stat().st_size),
                sourceReportSha256=RISK_REPORT,geometry=[w,h],gradient=spec,
                probes=inputs["probes"],variants=variants,nativeRunAuthorized=False,nativeModelsObserved=0)
    target=directory/"manifest.json"
    canonical=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    if mode=="generate":
        with target.open("xb") as stream:
            stream.write(canonical)
    if target.read_bytes()!=canonical:
        raise ValueError("Derived manifest differs")
    print(json.dumps({"variants":variants,"mode":mode}))


if __name__=="__main__":
    main()


