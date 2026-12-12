"""Compare local Gaia/NGSL flux ratios around STIS transition regions."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path
import runpy
import sys
import zipfile

PINS = {
    "comparison": "34776fa36a9c408a4ec4f6d583e4bbe1de4bbe8ec93a25449dcb0a6d723380aa",
    "variability": "61bc3d5a00ebece4dcf35974920459e36476222cc46d6c294a0b7a6c7899e6e9",
    "selection": "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150",
    "ngsl": "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47",
    "ingress": "77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e",
    "numerics": "1fa84c5d42d85c2d9c7be26faa3fb264acdb19e0370d49bd8ffef8124121eca6",
}
WINDOWS = {
    "beforeOverlap": [530, 550], "overlap": [550, 565], "afterOverlap": [565, 585],
    "beforeFringingRegion": [730, 750], "afterFringingOnset": [750, 770],
    "redBandLowerHalf": [800, 850], "redBandUpperHalf": [850, 900],
    "redControl": [900, 950],
}


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pinned input changed: {path.name}")
    return raw


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--gaia", type=Path)
    parser.add_argument("--ngsl", type=Path)
    parser.add_argument("--variability", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    gd = args.gaia or root.parent / "BKL046-GaiaXP-NGSL-acquisizione-v575"
    hd = args.ngsl or root.parent / "BKL046-GaiaXP-coorte-NGSL-v573"
    vd = args.variability or root.parent / "BKL046-NGSL-variabilita-v576"

    numerical_source = gd / "confronta-ngsl.py"
    read(numerical_source, PINS["numerics"])
    weights = runpy.run_path(str(numerical_source))["weights"]
    baseline = json.loads(read(gd / "riscontro-confronto-ngsl.json", PINS["comparison"]))
    variability = json.loads(read(vd / "riscontro.json", PINS["variability"]))
    reference = json.loads(read(hd / "riscontro.json", PINS["selection"]))
    admitted = json.loads(read(gd / "riscontro-coefficienti.json", PINS["ingress"]))
    a, b, c = ({row[key]:row for row in dataset}
               for dataset,key in ((baseline["targets"],"sourceId"),
                                   (variability["targets"],"sourceId"),
                                   (reference["selected"],"gaiaEdr3SourceId")))
    if len(admitted["targets"]) != 9 or {r["sourceId"] for r in admitted["targets"]} != a.keys() or a.keys() != b.keys():
        raise ValueError("Cohort mismatch")
    sys.path.insert(0,str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    from astropy.io import fits

    if version("gaiaxpy") != "2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    rows = []
    with zipfile.ZipFile(io.BytesIO(read(hd / "ngsl-v2.zip", PINS["ngsl"]))) as hst:
        for record in admitted["targets"]:
            source = record["sourceId"]
            ref = c[source]
            star = record["target"]
            if star != ref["target"] or star != a[source]["target"] or star != b[source]["target"]:
                raise ValueError("Target mapping differs")
            csv_path = gd / record["csv"]
            read(csv_path, record["csvSha256"])
            frame,wave = gaiaxpy.calibrate(csv_path,release="dr3",with_correlation=True,
                                          save_file=False,disable_info=True)
            if frame.shape != (1,4) or wave.shape != (343,) or str(int(frame.iloc[0]["source_id"])) != source:
                raise ValueError("Calibrated source differs")
            flux = np.asarray(frame.iloc[0]["flux"],dtype=float)*100
            raw = hst.read(ref["member"])
            if sha256(raw).hexdigest() != ref["hstSha256"]:
                raise ValueError("FITS member changed")
            with fits.open(io.BytesIO(raw),memmap=False) as image:
                columns = image[1].columns
                if (columns["WAVELENGTH"].unit.lower() != "angstroms"
                        or columns["FLUX"].unit.lower() != "flam"
                        or image[0].header["DATAQUAL"].lower() != "good"):
                    raise ValueError("Unexpected NGSL quality or units")
                h_wave = np.asarray(image[1].data["WAVELENGTH"],dtype=float)/10
                h_flux = np.asarray(image[1].data["FLUX"],dtype=float)
            if not np.all(np.diff(h_wave) > 0) or not np.all(np.diff(wave) > 0):
                raise ValueError("Nonmonotonic grid")

            def ratio(low,high):
                g = float(weights(np,wave,low,high) @ flux)
                h = weights(np,h_wave,low,high)
                covered = h > 0
                r = float(h[covered] @ h_flux[covered])
                if min(g,r) <= 0 or not np.isfinite([g,r]).all():
                    raise ValueError("Invalid integrated flux")
                return g/r

            for prev in a[source]["bins"]:
                computed = ratio(*prev["bandNm"])
                np.testing.assert_allclose(computed,1+prev["gaiaRelativeToNgsl"],rtol=1e-14)
            grey = 10**(-0.4*b[source]["greyMedianMagnitudeOffset"])
            ratios = {name:ratio(*span) for name,span in WINDOWS.items()}
            rows.append({"target":star,"sourceId":source,
                         "fluxRatioMinusOne":{k:v-1 for k,v in ratios.items()},
                         "greyRemovedResidual":{k:v/grey-1 for k,v in ratios.items()},
                         "overlapSideRatioChange":ratios["afterOverlap"]/ratios["beforeOverlap"]-1,
                         "fringingSideRatioChange":ratios["afterFringingOnset"]/ratios["beforeFringingRegion"]-1})

    result = {"schema":"BKL046-NGSL-STIS-window-diagnostic-v1","inputPins":PINS,
              "windowsNm":WINDOWS,"v575BandsRecovered":54,"targets":rows,
              "postHocDiagnostic":True,"instrumentCauseEstablished":False,"scientificClosures":0}
    out = (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible output")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"targets":len(rows),
                      "byBoo":next(r for r in rows if r["target"]=="HD123657"),
                      "maxControlJoinChange":max(abs(r["overlapSideRatioChange"]) for r in rows if r["target"]!="HD123657"),
                      "maxControlFringingChange":max(abs(r["fringingSideRatioChange"]) for r in rows if r["target"]!="HD123657")}))
if __name__ == "__main__":
    main()
