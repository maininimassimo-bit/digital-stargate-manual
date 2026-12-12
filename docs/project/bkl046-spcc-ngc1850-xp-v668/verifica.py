"""Project exact Gaia DR3 XP spectra and compare WFC3 narrowband count ratios."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import types
from zipfile import ZipFile


PLAN_SHA = "14b305cef8a9d6583fd0ca904cb9ef6e5cf7ffcd0575bb7267d8e8908b8514f7"
ARCHIVE_RECEIPT_SHA = "2989822d27be714aad3389b92a9c2850d428e6b530c3233acfb894cbcee8ccac"
UVIS_SHA = "573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e"
FILTER_HELPER_SHA = "2d8487408f08c5da059d16d3d5fe5fef7cade57a835ab0dfb9e1654c2e6fa949"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if sha(raw) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def source_data(folder, wanted):
    receipt = json.loads(read(folder/"acquisizione-partizione.json", ARCHIVE_RECEIPT_SHA))
    path = folder / receipt["file"]
    with path.open("rb") as stream:
        if path.stat().st_size != receipt["size"] or hashlib.file_digest(stream, "sha256").hexdigest() != receipt["sha256"]:
            raise ValueError("ESA partition SHA or size differs")
    rows = {}
    desired = {s.encode("ascii"):s for s in wanted}
    with gzip.open(path, "rb") as stream:
        header = next(line for line in stream if not line.startswith(b"#"))
        columns = next(csv.reader([header.decode("ascii")]))
        if columns[:2] != ["source_id","solution_id"] or len(set(columns))!=len(columns):
            raise ValueError("Invalid source partition columns")
        for line in stream:
            prefix = line.split(b",",1)[0]
            if prefix not in desired:
                continue
            sid = desired[prefix]
            if sid in rows:
                raise ValueError("Duplicate source ID in ESA partition")
            rows[sid] = line
    if rows.keys() != wanted:
        raise ValueError("Expected source ID missing from ESA partition")
    pins = []
    for sid, raw in sorted(rows.items()):
        row = dict(zip(columns,next(csv.reader([raw.decode("ascii")])),strict=True))
        if row["source_id"] != sid or not row["solution_id"].isdigit():
            raise ValueError("Unexpected source/solution ID")
        bands = {}
        for band in ("bp","rp"):
            n = int(row[f"{band}_n_parameters"])
            basis = int(row[f"{band}_basis_function_id"])
            coeff, errors, corridor = (json.loads(row[f"{band}_{key}"])
                                       for key in ("coefficients","coefficient_errors","coefficient_correlations"))
            if (n!=55 or basis<=0 or len(coeff)!=n or len(errors)!=n or len(corridor)!=1485
                    or not all(math.isfinite(x) for x in coeff)
                    or not all(math.isfinite(x) and x>0 for x in errors)
                    or not all(math.isfinite(x) and abs(x)<=1 for x in corridor)):
                raise ValueError("Invalid XP coefficients, errors or correlations")
            bands[band] = dict(basisId=basis, coefficients=n, packedCorrelations=len(corridor))
        pins.append(dict(sourceId=sid, solutionId=row["solution_id"], sha256=sha(header+raw), bands=bands))
    return pd.read_csv(io.BytesIO(header+b"".join(rows[sid] for sid in sorted(rows)))), pins


def weight_vector(wave, tw, transmission, lo, hi, helper):
    q, w = helper.quadrature(lo,hi,wave,tw)
    weight=w*q*np.interp(q,tw,transmission,left=0,right=0)
    idx=np.clip(np.searchsorted(wave,q,side="right")-1,0,len(wave)-2)
    right=(q-wave[idx])/(wave[idx+1]-wave[idx])
    return np.bincount(idx,weight*(1-right),minlength=len(wave)) + np.bincount(
        idx+1,weight*right,minlength=len(wave))


def calibrated(data, curve_grid, want_corr):
    df, wave = gaiaxpy.calibrate(data, sampling=curve_grid, release="dr3",
                                 with_correlation=want_corr, save_file=False, disable_info=True)
    by_id = {str(int(row.source_id)):row for row in df.itertuples(index=False)}
    if len(by_id)!=3 or len(df)!=3 or not np.all(np.diff(wave)>0):
        raise ValueError("Unexpected calibration result")
    return wave, by_id


def main(args, helper):
    folder=args.directory
    plan=json.loads(read(folder/"protocollo.json",PLAN_SHA))
    observation=json.loads(read(args.measured,plan["measuredReportSha256"]))
    field, = [f for f in observation["fields"] if f["field"]=="ngc1850"]
    observations=field["measurements"]
    ids=set(observations)
    if len(ids)!=3 or field["measuredInAllThree"]!=len(ids) or field["proposal"]!=11923:
        raise ValueError("Observed comparison sample differs")
    data,pins=source_data(folder,ids)
    anchor=max(observations,key=lambda sid:observations[sid]["F656N"]["rateElectronsPerSecond"])
    lo,hi=plan["comparisonRangeNm"]
    dense=np.linspace(lo,hi,round((hi-lo)/plan["denseStepNm"])+1)
    wave_default, default=calibrated(data,None,True)
    wave_dense, custom=calibrated(data,dense,False)
    np.testing.assert_array_equal(wave_dense,dense)
    if set(default)!=ids or set(custom)!=ids or len(wave_default)!=343:
        raise ValueError("Gaia identity or grid differs")
    weights = {}
    curve_pins = {}
    with ZipFile(io.BytesIO(read(args.uvis,UVIS_SHA))) as z:
        for f in plan["filters"]:
            member=f"wfc3_{plan['chip']}_{f.lower()}.txt"
            raw=z.read(member)
            tw, transmission=np.loadtxt(io.BytesIO(raw)).T
            tw=tw/10
            if not (np.all(np.diff(tw)>0) and np.all(np.isfinite(transmission))
                    and np.all((transmission>=0)&(transmission<=1))):
                raise ValueError("Invalid STScI response")
            weights[f]=tuple(weight_vector(w,tw,transmission,lo,hi,helper) for w in (wave_default,wave_dense))
            curve_pins[f]=sha(raw)
    output=[]
    for sid in sorted(ids):
        a,b=default[sid],custom[sid]
        if not (np.isfinite(a.flux).all() and np.isfinite(b.flux).all() and
                np.isfinite(a.flux_error).all() and np.all(a.flux_error>0)):
            raise ValueError("Nonfinite Gaia calibrated row")
        li,lj=np.tril_indices(len(wave_default),k=-1)
        packed=np.asarray(a.correlation)
        if packed.shape!=li.shape or not np.all(np.isfinite(packed)&(np.abs(packed)<=1+1e-12)):
            raise ValueError("Invalid Gaia correlation")
        covariance=np.eye(len(wave_default))
        covariance[li,lj]=covariance[lj,li]=packed
        covariance*=np.outer(a.flux_error,a.flux_error)
        gaia_default={f:float(u@a.flux) for f,(u,_) in weights.items()}
        gaia_dense={f:float(v@b.flux) for f,(_,v) in weights.items()}
        if min(gaia_default.values())<=0 or min(gaia_dense.values())<=0:
            raise ValueError("Nonpositive projected Gaia flux")
        rgb={}
        for f in ("F502N","F673N"):
            den="F656N"
            gd=gaia_dense[f]/gaia_dense[den]
            g0=gaia_default[f]/gaia_default[den]
            v=weights[f][0]/gaia_default[f]-weights[den][0]/gaia_default[den]
            sigma=float(np.sqrt(v@covariance@v))
            h3,h5=(observations[sid][f][key]/observations[sid][den][key]
                   for key in ("rateElectronsPerSecond","largeApertureElectronsPerSecond"))
            rgb[f]=dict(predictedGaiaRatio=gd, defaultRelativeToDenseRatio=g0/gd-1,
                        formalGaiaLogRatioSigma=sigma, measuredAt3Pixels=h3,measuredAt5Pixels=h5,
                        observedToPredicted3Pixels=h3/gd,observedToPredicted5Pixels=h5/gd)
        output.append(dict(sourceId=sid,ratios=rgb))
    reference=next(s["ratios"] for s in output if s["sourceId"]==anchor)
    for s in output:
        for f in s["ratios"]:
            for n in (3,5):
                k=f"observedToPredicted{n}Pixels"
                s["ratios"][f][f"doubleRatioRelativeResidual{n}Pixels"]=s["ratios"][f][k]/reference[f][k]-1
    return dict(schema=plan["schema"],planSha256=PLAN_SHA,sourceReceipts=pins,
                filterSha256=curve_pins, anchor=anchor,sources=output,
                epochThroughputCorrectionApplied=False, apertureCorrectionApplied=False,
                independentPhotometricCalibrationValidated=False,scientificClosures=0)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    for arg in ("site","directory","measured","uvis","filter-helper"):
        parser.add_argument("--"+arg,type=Path,required=True)
    args=parser.parse_args()
    helper=types.ModuleType("frozen_filter_helper")
    exec(compile(read(args.filter_helper,FILTER_HELPER_SHA),str(args.filter_helper),"exec"),helper.__dict__)
    sys.path.insert(0,str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    import pandas as pd
    if gaiaxpy.__version__!="2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    helper.np=np
    print(json.dumps(main(args,helper),indent=2,allow_nan=False))