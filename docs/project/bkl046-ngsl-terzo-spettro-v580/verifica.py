"""Compare the CaT ground-based spectrum with Gaia and HST on common windows."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import zipfile

CAT = "3d55bb495b20b2874a6c4b618226cb45acc83e5ec02468563ba73c7e8a6fe706"
NGSL = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
HST = "a6bc5a7847772d726f6abb791ddafa8e6301dfa40bb179593f29f667b9a3eda6"
INGRESS = "77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e"
METHOD = "1fa84c5d42d85c2d9c7be26faa3fb264acdb19e0370d49bd8ffef8124121eca6"
SOURCE = "1505343882144388864"
BANDS = [(840,850),(850,860),(860,870),(870,880),(880,890),(890,900)]
ANCHOR = (840,900)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--gaia", type=Path)
    parser.add_argument("--ngsl", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    gd = args.gaia or root.parent/"BKL046-GaiaXP-NGSL-acquisizione-v575"
    hd = args.ngsl or root.parent/"BKL046-GaiaXP-coorte-NGSL-v573"
    ref = gd/"confronta-ngsl.py"
    read(ref,METHOD)
    weights = runpy.run_path(str(ref))["weights"]
    sys.path.insert(0,str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    from astropy.io import fits

    if version("gaiaxpy") != "2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    data = read(root/"CaT_library_v9.1_FITS.tar.gz",CAT)
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        members = [x for x in t.getmembers() if x.name=="scan405.fits" and x.isfile()]
        if len(t.getmembers())!=706 or len(members)!=1:
            raise ValueError("Archive member list differs")
        cat = t.extractfile(members[0]).read()
    with fits.open(io.BytesIO(cat),memmap=False) as f:
        h = f[0].header
        cflux = np.asarray(f[0].data,dtype=float)
        if h["OBJECT"]!="HD123657" or cflux.shape!=(1,790) or h["CRVAL1"]!=8348.85 or h["CDELT1"]!=0.85:
            raise ValueError("CaT identity or dispersion differs")
        air = h["CRVAL1"]+np.arange(790)*h["CDELT1"]
        cflux = cflux[0]
    # Standard-air refractive-index conversion in the optical (Morton 1991).
    cw = air*(1+6.4328e-5+2.94981e-2/(146-(1e4/air)**2)+2.5540e-4/(41-(1e4/air)**2))/10

    with zipfile.ZipFile(io.BytesIO(read(hd/"ngsl-v2.zip",NGSL))) as z:
        hst = z.read("h_stis_ngsl_hd123657_v2.fits")
    if sha256(hst).hexdigest()!=HST:
        raise ValueError("NGSL member differs")
    with fits.open(io.BytesIO(hst),memmap=False) as f:
        if f[0].header["TARGNAME"]!="HD123657" or f[1].columns["WAVELENGTH"].unit.lower()!="angstroms":
            raise ValueError("NGSL identity or units differ")
        hw = np.asarray(f[1].data["WAVELENGTH"],dtype=float)/10
        hf = np.asarray(f[1].data["FLUX"],dtype=float)

    ingress = json.loads(read(gd/"riscontro-coefficienti.json",INGRESS))
    row, = [r for r in ingress["targets"] if r["sourceId"]==SOURCE and r["target"]=="HD123657"]
    path = gd/row["csv"]
    read(path,row["csvSha256"])
    frame,gw = gaiaxpy.calibrate(path,release="dr3",with_correlation=True,save_file=False,disable_info=True)
    if frame.shape!=(1,4) or gw.shape!=(343,) or str(int(frame.iloc[0]["source_id"]))!=SOURCE:
        raise ValueError("Calibrated source differs")
    gf = np.asarray(frame.iloc[0]["flux"],dtype=float)
    spectra = {"CaT":(cw,cflux),"Gaia":(gw,gf),"HST":(hw,hf)}

    def integral(wave, flux, interval):
        if not np.all(np.diff(wave)>0):
            raise ValueError("Nonmonotonic grid")
        w = weights(np,wave,*interval)
        result = float(w[w>0] @ flux[w>0])
        if not np.isfinite(result) or result <= 0:
            raise ValueError("Nonpositive flux")
        return result

    base = {k:integral(*s,ANCHOR) for k,s in spectra.items()}
    ratios = []
    for span in BANDS:
        flux = {k:integral(*s,span)/base[k] for k,s in spectra.items()}
        ratios.append({"bandNm":span,"fractionOfAnchor":flux,"GaiaOverCaTMinusOne":flux["Gaia"]/flux["CaT"]-1,
                       "HSTOverCaTMinusOne":flux["HST"]/flux["CaT"]-1})
    report = {"schema":"BKL046-HD123657-CaT-shape-v1","gaiaSourceId":SOURCE,
              "catArchiveSha256":CAT,"catMember":"scan405.fits","catMemberSha256":sha256(cat).hexdigest(),
              "catVacuumCoverageNm":[float(cw[0]),float(cw[-1])],
              "ngslMemberSha256":HST,"gaiaRowSha256":row["csvSha256"],
              "normalizedToBandNm":ANCHOR,"absoluteCalibrationTested":False,
              "matchedResolutionOrEpoch":False,"scientificClosures":0,"results":ratios}
    out = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"results":ratios}))


if __name__ == "__main__":
    main()
