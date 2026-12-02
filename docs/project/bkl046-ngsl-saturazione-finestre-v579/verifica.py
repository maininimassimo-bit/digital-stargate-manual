"""Locate flagged STIS columns on the nominal FLT dispersion axis."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

ACQUISITION = "2fcfd6afa6d40d34b38e9f6ab6b36dfd5537dfa8746cc338512740be08b93b71"
REPEAT = "d0f98ebe72c455140c1832ac40624ca9ec1289bc1c002b27ed5b541e87cbc059"
WINDOW = "d7dd146b06d48e3ed12fa48f28de582c2d1cf47b5e53dd52d1572e52213f737d"
SHIFTS_NM = (-2, -1, 0, 1, 2)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Evidence changed: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--exposures", type=Path)
    parser.add_argument("--windows", type=Path)
    args = parser.parse_args()
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    from astropy.io import fits

    root = Path(__file__).resolve().parent
    inputs = args.exposures or root.parent/"BKL046-NGSL-STIS-esposizioni-v578"
    wd = args.windows or root.parent/"BKL046-NGSL-finestre-STIS-v577"
    acquire = json.loads(read(inputs/"acquisizione.json",ACQUISITION))
    repeat = json.loads(read(inputs/"riscontro-ripetibilita.json",REPEAT))
    windows = json.loads(read(wd/"riscontro.json",WINDOW))["windowsNm"]
    centers = {r["file"]:r for r in repeat["exposures"]}
    by_grating, details = {}, []
    for exp in acquire["products"]:
        if exp["product"] != "flt":
            continue
        leaf = exp["file"]
        with fits.open(io.BytesIO(read(inputs/leaf,exp["sha256"])),memmap=False) as image:
            h = image["SCI",1].header
            dq = np.asarray(image["DQ",1].data,dtype=np.uint16)
            if (dq.shape != (128,1024) or h["LTV1"] != 0 or h["LTM1_1"] != 1
                    or h["SHIFTA1"] != 0 or image[0].header["WAVECORR"] != "OMIT"):
                raise ValueError("Unexpected FLT geometry")
            wave = (h["CRVAL1"] + (np.arange(1,1025)-h["CRPIX1"])*h["CD1_1"])/10
        ctr = centers[leaf]["traceRowZeroBased"]
        flags = dq[ctr-5:ctr+6] & 256
        if int(np.count_nonzero(flags)) != centers[leaf]["traceSaturationFlagged"]:
            raise ValueError("Saturation flag count differs")
        saturated = np.any(flags != 0,axis=0)
        by_grating.setdefault(exp["grating"],[]).append((wave,saturated))
        details.append({"file":leaf,"nominalCoverageNm":[float(wave[0]),float(wave[-1])],
                        "saturationFlaggedColumns":int(np.count_nonzero(saturated))})

    regions = {}
    for grating, pair in by_grating.items():
        (grid,first),(other,second) = pair
        if not np.array_equal(grid,other) or np.any(np.diff(grid)<=0):
            raise ValueError("The pair lacks a shared nominal axis")
        out = {}
        for label,(lo,hi) in windows.items():
            variants = []
            for shift in SHIFTS_NM:
                trial = grid+shift
                if lo < trial[0] or hi > trial[-1]:
                    variants.append({"shiftNm":shift,"fullNominalCoverage":False})
                    continue
                select = (trial>=lo)&(trial<hi)
                n = int(np.count_nonzero(select))
                if n < 2:
                    raise ValueError("Insufficient sampling of a diagnostic window")
                both = int(np.count_nonzero(select&first&second))
                any_flag = int(np.count_nonzero(select&(first|second)))
                variants.append({"shiftNm":shift,"fullNominalCoverage":True,"columns":n,
                                 "bothExposuresFlagged":both,"atLeastOneFlagged":any_flag,
                                 "bothFraction":both/n,"atLeastOneFraction":any_flag/n})
            out[label] = variants
        regions[grating] = out

    report = {"schema":"BKL046-STIS-nominal-saturation-windows-v1",
              "pins":{"acquisition":ACQUISITION,"replicates":REPEAT,"windows":WINDOW},
              "nominalAxis":"FITS_LINEAR_DISPERSION_WITH_NO_WAVECAL",
              "shiftTestIsSensitivityNotCalibrationBound":True,"ngslCustomDispersionApplied":False,
              "effectOnCombinedFluxMeasured":False,"scientificClosures":0,
              "windowsNm":windows,"exposures":details,"regions":regions}
    data = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(data)
    if file.read_bytes()!=data:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(data).hexdigest(),
                      "nominal":{g:{k:v[2] for k,v in x.items()} for g,x in regions.items()}}))


if __name__ == "__main__":
    main()
