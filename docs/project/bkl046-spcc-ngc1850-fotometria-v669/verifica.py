"""Reconcile NGC 1850 ratios with exact WFC3 calibration products."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import types


PLAN_SHA = "225784c1bc40a92d8de61a6e881207de332f5e62ab3de7dd4237d9cad303d5b5"
MEASURE_HELPER_SHA = "73037c69449ef84f5084d7b26b4d4f0dbac70f0f37381b8164f3f248ba2864bb"
MEASURE_PLAN_SHA = "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4"
BANDS = ("F502N","F656N","F673N")
KEYS = {3:"rateElectronsPerSecond",5:"largeApertureElectronsPerSecond"}


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def table_at(imp,key,mode,epoch):
    rows = [r for r in imp[key].data if r["OBSMODE"].lower()==mode]
    row, = rows
    n=row["NELEM1"]
    grid=row["PAR1VALUES"][:n]
    values=row[row["DATACOL"]][:n]
    if row["PAR1NAMES"]!="MJD#" or not grid[0]<=epoch<=grid[-1] or not np.all(np.diff(grid)>0):
        raise ValueError(f"Invalid sensitivity curve: {key}, {mode}")
    return float(np.interp(epoch,grid,values))


def measure_images(args, plan, helper, observations):
    folder=args.images
    source_plan=json.loads(checked(folder/"protocollo.json",MEASURE_PLAN_SHA))
    config=source_plan["gaia"]["ngc1850"]
    cats, *_ = helper.parse_catalog(checked(folder/"ngc1850-gaia-asu.tsv",config["catalogSha256"]),config)
    catalog={row[0]:row for row in cats if row[0] in observations}
    if catalog.keys()!=observations.keys():
        raise ValueError("Selected catalogue IDs differ")
    receipts=json.loads(checked(folder/"acquisizione-fits.json",plan["fitsReceiptSha256"]))
    traces={}
    values={sid:{} for sid in catalog}
    imp_data=checked(args.directory/"51c1638pi_imp.fits",plan["imphttabSha256"])
    pam=fits.getdata(io.BytesIO(checked(args.directory/"UVIS2wfc3_map.fits",plan["pamSha256"])))
    with fits.open(io.BytesIO(imp_data)) as imp:
        for record in receipts:
            name=record["name"]
            if not name.startswith("ibch"):
                continue
            path=folder/name
            with path.open("rb") as stream:
                if path.stat().st_size!=record["bytes"] or hashlib.file_digest(stream,"sha256").hexdigest()!=record["sha256"]:
                    raise ValueError("Source image mismatch")
            with fits.open(path,memmap=False) as image:
                h=image[0].header
                f=h["FILTER"]
                if (f not in BANDS or f in traces or h["PROPOSID"]!=11923 or
                        h["IMPHTTAB"]!="iref$51c1638pi_imp.fits" or h["FLUXCORR"]!="COMPLETE" or
                        h["PCTECORR"]!="OMIT" or h["PHOTCORR"]!="COMPLETE"):
                    raise ValueError("Image calibration state differs")
                sci,=[t for t in image if t.name=="SCI" and t.header["CCDCHIP"]==2]
                fmt=sci.header
                if fmt["BUNIT"]!="ELECTRONS" or not h["SUBARRAY"] or fmt["LTM1_1"]!=1 or fmt["LTM2_2"]!=1:
                    raise ValueError("Unexpected subarray projection")
                x,y=-fmt["LTV1"],-fmt["LTV2"]
                if min(x,y)<0 or not x.is_integer() or not y.is_integer():
                    raise ValueError("Invalid PAM offsets")
                x,y=int(x),int(y)
                height,width=sci.data.shape
                sub=pam[y:y+height,x:x+width]
                if sub.shape!=sci.data.shape or not np.all(np.isfinite(sub)&(sub>0)):
                    raise ValueError("Bad PAM slice")
                mode=f"wfc3,uvis2,{f.lower()},mjd#"
                mjd=float(h["EXPSTART"])
                mjd_ref=55008.0
                ref=table_at(imp,"PHTFLAM2",mode,mjd_ref)
                epoch=table_at(imp,"PHTFLAM2",mode,mjd)
                epoch_1=table_at(imp,"PHTFLAM1",mode.replace("uvis2","uvis1"),mjd)
                np.testing.assert_allclose([epoch,epoch_1,epoch/epoch_1],
                                           [h["PHTFLAM2"],h["PHTFLAM1"],h["PHTRATIO"]],
                                           rtol=2e-6,atol=0)
                traces[f]=dict(dataset=h["ROOTNAME"],mjd=mjd,referencePhtflam2=ref,
                               epochPhtflam2=epoch,tableOverHeaderPhtflam2=epoch/h["PHTFLAM2"],
                               countTransfer=ref/epoch,fluxcorrScale=h["PHTRATIO"],pamOffset=[x,y])
                ver=fmt["EXTVER"]
                err,dq=image["ERR",ver].data,image["DQ",ver].data
                seconds=float(h["EXPTIME"])
                dt=Time((mjd+float(h["EXPEND"]))/2,format="mjd").jyear-2016.0
                sky=[]
                for row in catalog.values():
                    _,ra,dec,pmra,pmdec,*_=row
                    sky.append([(ra+pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))))%360,dec+pmdec*dt/3_600_000])
                pixels=WCS(fmt,fobj=image).all_world2pix(np.asarray(sky),0,tolerance=1e-6,quiet=True)
                corrected_science=sci.data*sub
                corrected_err=err*sub
                for sid,(xx,yy) in zip(catalog,pixels,strict=True):
                    status, raw, _=helper.measure(sci.data,err,dq,xx,yy,seconds,source_plan)
                    after,pam_counts,_=helper.measure(corrected_science,corrected_err,dq,xx,yy,seconds,source_plan)
                    if status!="measured" or after!="measured":
                        raise ValueError(f"Selected source failed replay: {sid}")
                    np.testing.assert_allclose([raw[k] for k in KEYS.values()],
                                               [observations[sid][f][k] for k in KEYS.values()],
                                               rtol=2e-12,atol=0)
                    values[sid][f]={n:pam_counts[k] for n,k in KEYS.items()}
    if traces.keys()!=set(BANDS):
        raise ValueError("Missing filter calibration")
    return traces,values


def main(args):
    p=args.directory
    plan=json.loads(checked(p/"protocollo.json",PLAN_SHA))
    prior=json.loads(checked(args.predictions,plan["predictionReportSha256"]))
    report=json.loads(checked(args.images/"riscontro.json",plan["measuredReportSha256"]))
    obs=next(x["measurements"] for x in report["fields"] if x["field"]=="ngc1850")
    predicted={row["sourceId"]:row["ratios"] for row in prior["sources"]}
    if obs.keys()!=predicted.keys() or len(obs)!=3:
        raise ValueError("Comparison sample differs")
    src=checked(args.images/"verifica.py",MEASURE_HELPER_SHA)
    helper=types.ModuleType("frozen_measurement")
    exec(compile(src,"v667", "exec"),helper.__dict__)
    helper.np,helper.SkyCoord,helper.u,helper.cKDTree=np,SkyCoord,u,cKDTree
    calibrations,raws=measure_images(args,plan,helper,obs)
    ee_raw=checked(p/"wfc3uvis2_aper_007_syn.csv",plan["eeTableSha256"])
    ee={}
    for row in csv.DictReader(io.StringIO(ee_raw.decode())):
        if row["FILTER"] in BANDS:
            ee[row["FILTER"]]={n:float(row[key]) for n,key in ((3,"APER#0.12"),(5,"APER#0.20"))}
    if ee.keys()!=set(BANDS) or not all(0<b[3]<b[5]<1 for b in ee.values()):
        raise ValueError("Invalid aperture fractions")
    results={}
    for sid,by_filter in predicted.items():
        stats={}
        for f,pred in by_filter.items():
            ref="F656N"
            epoch_ratio=calibrations[f]["countTransfer"]/calibrations[ref]["countTransfer"]
            flux_ratio=calibrations[ref]["fluxcorrScale"]/calibrations[f]["fluxcorrScale"]
            gaia=pred["predictedGaiaRatio"]
            for n in KEYS:
                pam_ratio=raws[sid][f][n]/raws[sid][ref][n]
                ee_ratio=ee[ref][n]/ee[f][n]
                stats[f,n]=dict(numerator=f,radiusPixels=n,rawResidual=pred[f"observedToPredicted{n}Pixels"]-1,
                               pamResidual=pam_ratio/gaia-1,
                               inverseFluxcorrResidual=pam_ratio*flux_ratio/gaia-1,
                               apertureResidual=pam_ratio*flux_ratio*ee_ratio/gaia-1,
                               correctedResidual=pam_ratio*flux_ratio*ee_ratio/(gaia*epoch_ratio)-1)
        results[sid]=stats
    anchor=prior["anchor"]
    for sid, stats in results.items():
        for key,row in stats.items():
            row["correctedDoubleRatioResidual"]=(1+row["correctedResidual"])/(1+results[anchor][key]["correctedResidual"])-1
    return dict(schema=plan["schema"],planSha256=PLAN_SHA,filterCalibrations=calibrations,
                eeFractions=ee,anchor=anchor,results=[dict(sourceId=sid, ratios=list(value.values()))
                for sid,value in sorted(results.items())],correctedForCTE=False,
                independentPhotometricCalibrationValidated=False,scientificClosures=0)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("site","directory","images","predictions"):
        parser.add_argument("--"+arg,type=Path,required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS
    from scipy.spatial import cKDTree
    print(json.dumps(main(args),indent=2,allow_nan=False))