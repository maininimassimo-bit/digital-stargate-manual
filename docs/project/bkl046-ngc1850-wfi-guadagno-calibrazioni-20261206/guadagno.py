"""Measure photon-transfer gain from matched WFI screen-flat and bias pairs."""
from collections import defaultdict
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np

CHIPS = (1, 4)
TILE = 192
STARTS = tuple(product((240, 680, 1120, 1560), (260, 1210, 2160, 3110)))
MAX_ADU = 55000


def open_verified(stack, root, entry):
    path = root / "fits" / entry["file"]
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest() == entry["sha256"]
    assert entry["length"] == path.stat().st_size
    ff = stack.enter_context(fits.open(path,memmap=True,do_not_scale_image_data=True))
    assert ff[0].header["ARCFILE"].removesuffix(".fits") == entry["id"]
    return ff


def conditions(ff, chip):
    ph, h = ff[0].header, ff[chip].header
    assert h["EXTNAME"] == f"WIN1.CHIP{chip}.OUT1"
    assert (h["ESO DET OUT1 PRSCX"],h["ESO DET OUT1 OVSCX"],h["ESO DET OUT1 NX"],h["ESO DET OUT1 NY"]) == (48,48,2046,4098)
    return dict(instrument=ph["INSTRUME"], readMode=ph["ESO DET READ MODE"],
                readSpeed=ph["ESO DET READ SPEED"], id=h[f"ESO DET CHIP{chip} ID"],
                amplifier=h["ESO DET OUT1 ID"], conad=h["ESO DET OUT1 CONAD"])


def tile_data(hdu, x, y):
    raw = hdu.data[y:y+TILE,x:x+TILE].astype(np.float64)
    return (raw*hdu.header.get("BSCALE",1)+hdu.header.get("BZERO",0)).ravel()


def var_plane(a, basis):
    residual = a - basis @ (basis.T @ a)
    return float((residual @ residual)/(len(a)-basis.shape[1]))


def quantiles(values):
    return [float(p) for p in np.quantile(values,[.25,.5,.75])]


def analyze(root, source, pairs, manifest):
    by_id = {r["id"]:r for r in manifest}
    yy,xx=np.indices((TILE,TILE),dtype=float)
    design=np.column_stack((np.ones(TILE*TILE),xx.ravel(),yy.ravel()))
    basis=np.linalg.qr(design,mode="reduced")[0]
    results=[]
    for night, group in pairs.items():
        by_chip = defaultdict(list)
        with ExitStack() as stack:
            datasets={k:[open_verified(stack,root,by_id[i]) for i in v] for k,v in group.items()}
            science_time = "25" if night == "night25" else "26"
            science_paths = [p for p in source.glob(f"WFI.2002-09-{science_time}T*.fits")]
            science = [stack.enter_context(fits.open(p,memmap=True,do_not_scale_image_data=True))
                       for p in sorted(science_paths)]
            assert len(science) == 2
            for chip in CHIPS:
                cfg = conditions(science[0],chip)
                assert all(conditions(f,chip)==cfg for f in science)
                assert all(conditions(ff,chip)==cfg for frame_set in datasets.values() for ff in frame_set)
                assert all(f[0].header["ESO DPR TYPE"]=="BIAS" for f in datasets["bias"])
                for label in ("flatA","flatB"):
                    a,b=datasets[label]
                    assert a[0].header["ESO DPR TYPE"] == b[0].header["ESO DPR TYPE"] == "FLAT,SCREEN"
                    exp = [float(f[0].header["EXPTIME"]) for f in (a,b)]
                    assert abs(exp[0]-exp[1]) < .02
                    tiles=[]
                    for x,y in STARTS:
                        b1,b2 = [tile_data(ff[chip],x,y) for ff in datasets["bias"]]
                        f1,f2 = [tile_data(ff[chip],x,y) for ff in (a,b)]
                        bias=(b1+b2)/2
                        s1,s2 = float((f1-bias).mean()),float((f2-bias).mean())
                        baseline = var_plane(b1-b2,basis)/2
                        reason=None
                        if min(s1,s2) < 1000:
                            reason="insufficientSignal"
                        elif max(f1.max(),f2.max()) > MAX_ADU:
                            reason="highADU"
                        elif abs(s1-s2)/max(s1,s2)>.10:
                            reason="flatMismatchOverTenPercent"
                        if reason:
                            tiles.append(dict(x=x,y=y,rawSignalMeansADU=[s1,s2],reason=reason))
                            continue
                        q=s1/s2
                        # Preserve the measured bias spatial pattern. The averaged bias
                        # introduces read-noise proportional to (1-q)^2 in the difference.
                        variance=var_plane(f1-q*f2-(1-q)*bias,basis)
                        corrected=variance-(1+q*q+(1-q)**2*.5)*baseline
                        assert corrected > 0
                        gain=(s1+q*q*s2)/corrected
                        tiles.append(dict(x=x,y=y,rawSignalMeansADU=[s1,s2],
                                          flatRatio=q,gainElectronPerADU=gain,
                                          readNoiseADU=float(np.sqrt(baseline))))
                    gains=[t["gainElectronPerADU"] for t in tiles if "gainElectronPerADU" in t]
                    if gains:
                        by_chip[chip].extend(gains)
                    results.append(dict(night=night,chip=chip,detectorConfiguration=cfg,
                                        pair=label,exposureSeconds=exp,usableTiles=len(gains),
                                        gainQuartilesElectronPerADU=quantiles(gains) if gains else [],
                                        tiles=tiles))
    return results


def main(root,source,output):
    raw=json.loads((root/"manifest-grezzi.json").read_bytes())
    expanded=json.loads((root/"manifest-fits.json").read_bytes())
    results=analyze(root,source,raw["pairs"],expanded)
    report=dict(schema="BKL046_WFI_200209_PHOTON_TRANSFER_V1",calibrationFrames=expanded,
                tileSize=TILE, cutoffRawADU=MAX_ADU,
                readModeAndOutputMatchScience=True,scalingAndPlaneDetrendingApplied=True,
                calibrationCoversAbsoluteHalphaFlux=False,spectralReferenceQualified=False,
                results=results)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
