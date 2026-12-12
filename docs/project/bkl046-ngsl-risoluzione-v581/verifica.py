"""Test Gaussian RP-resolution proxies for the BY Boo spectral comparison."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import zipfile

BASELINE_CODE = "2ae859ae67184bfcd100ea493e8d93a4bb8b6a8873efd9a32a377f375114e60d"
BASELINE_RESULT = "fa1636d176d2d8d33f8f0a31a5c134e4798470eff999a570297a16d40b71abb5"
BANDS = ((853,863),(863,873),(873,883))
ANCHOR = (853,883)
RESOLUTIONS = (70,85,100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--gaia", type=Path)
    parser.add_argument("--ngsl", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    original = args.baseline or root.parent/"BKL046-NGSL-terzo-spettro-v580"
    gd = args.gaia or root.parent/"BKL046-GaiaXP-NGSL-acquisizione-v575"
    hd = args.ngsl or root.parent/"BKL046-GaiaXP-coorte-NGSL-v573"
    ref = original/"verifica.py"
    if sha256(ref.read_bytes()).hexdigest()!=BASELINE_CODE:
        raise ValueError("Pinned v580 verifier changed")
    old = runpy.run_path(str(ref))
    read = old["read"]
    previous = json.loads(read(original/"riscontro.json",BASELINE_RESULT))
    method = gd/"confronta-ngsl.py"
    read(method,old["METHOD"])
    weights = runpy.run_path(str(method))["weights"]
    sys.path.insert(0,str(args.site.resolve()))
    sys.addaudithook(old["offline"])
    import gaiaxpy
    import numpy as np
    from astropy.io import fits

    if old["version"]("gaiaxpy")!="2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    data = read(original/"CaT_library_v9.1_FITS.tar.gz",old["CAT"])
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        cat = t.extractfile(previous["catMember"]).read()
    if sha256(cat).hexdigest()!=previous["catMemberSha256"]:
        raise ValueError("CaT member differs")
    with fits.open(io.BytesIO(cat),memmap=False) as f:
        h = f[0].header
        air = h["CRVAL1"]+np.arange(h["NAXIS1"])*h["CDELT1"]
        cflux = np.asarray(f[0].data[0],dtype=float)
    cw = air*(1+6.4328e-5+2.94981e-2/(146-(1e4/air)**2)+2.5540e-4/(41-(1e4/air)**2))/10
    with zipfile.ZipFile(io.BytesIO(read(hd/"ngsl-v2.zip",old["NGSL"]))) as z:
        hst = z.read("h_stis_ngsl_hd123657_v2.fits")
    if sha256(hst).hexdigest()!=old["HST"]:
        raise ValueError("NGSL member differs")
    with fits.open(io.BytesIO(hst),memmap=False) as f:
        hw = np.asarray(f[1].data["WAVELENGTH"],dtype=float)/10
        hf = np.asarray(f[1].data["FLUX"],dtype=float)

    ingress = json.loads(read(gd/"riscontro-coefficienti.json",old["INGRESS"]))
    row, = [r for r in ingress["targets"] if r["sourceId"]==old["SOURCE"]]
    path = gd/row["csv"]
    read(path,row["csvSha256"])
    frame,gw = gaiaxpy.calibrate(path,release="dr3",with_correlation=True,save_file=False,disable_info=True)
    if frame.shape!=(1,4) or gw.shape!=(343,) or str(int(frame.iloc[0]["source_id"]))!=old["SOURCE"]:
        raise ValueError("Calibrated source changed")
    gf = np.asarray(frame.iloc[0]["flux"],dtype=float)

    def integral(wave, flux, interval):
        w = weights(np,wave,*interval)
        used = w>0
        value = float(w[used] @ flux[used])
        if not np.isfinite(value) or value<=0:
            raise ValueError("Invalid integral")
        return value

    def normalized(wave,flux):
        if not np.all(np.diff(wave)>0):
            raise ValueError("Nonmonotonic grid")
        denom = integral(wave,flux,ANCHOR)
        return np.array([integral(wave,flux,span)/denom for span in BANDS])

    def blur(wave,flux,resolution,step):
        n = round((ANCHOR[1]-ANCHOR[0])/step)
        evaluation = np.linspace(*ANCHOR,n+1)
        offsets = np.linspace(-3,3,601)
        sigma = evaluation/(resolution*2*np.sqrt(2*np.log(2)))
        where = evaluation[:,None]+sigma[:,None]*offsets
        if where.min()<wave[0] or where.max()>wave[-1]:
            raise ValueError("Kernel crosses input boundary")
        kernel = np.exp(-0.5*offsets**2)
        kernel[[0,-1]] *= 0.5
        kernel /= kernel.sum()
        np.testing.assert_allclose(kernel.sum(),1,rtol=0,atol=2e-15)
        smoothed = np.interp(where,wave,flux) @ kernel
        return normalized(evaluation,smoothed)

    g = normalized(gw,gf)
    results = []
    for r in (None,*RESOLUTIONS):
        if r is None:
            c,h = normalized(cw,cflux),normalized(hw,hf)
        else:
            c,h = blur(cw,cflux,r,0.05),blur(hw,hf,r,0.05)
            np.testing.assert_allclose(c,blur(cw,cflux,r,0.1),rtol=5e-5,atol=0)
            np.testing.assert_allclose(h,blur(hw,hf,r,0.1),rtol=5e-5,atol=0)
        gaia, hst = g/c-1,h/c-1
        results.append({"gaussianResolvingPower":r,"GaiaOverCaTMinusOne":gaia.tolist(),
                        "HSTOverCaTMinusOne":hst.tolist(),
                        "bandsHstCloser":int(np.count_nonzero(np.abs(hst)<np.abs(gaia))),
                        "gaiaRmsFraction":float(np.sqrt(np.mean(gaia**2))),
                        "hstRmsFraction":float(np.sqrt(np.mean(hst**2)))})
    report = {"schema":"BKL046-CaT-Gaussian-resolution-sensitivity-v1",
              "v580Sha256":BASELINE_RESULT,"bandsNm":BANDS,"anchorNm":ANCHOR,
              "kernelTruncationSigma":3,"evaluationStepNm":0.05,
              "kernelIsSourceSpecificGaiaLsf":False,"gaiaSmoothed":False,
              "absoluteFluxTested":False,"scientificClosures":0,"results":results}
    out = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"results":results}))


if __name__ == "__main__":
    main()
