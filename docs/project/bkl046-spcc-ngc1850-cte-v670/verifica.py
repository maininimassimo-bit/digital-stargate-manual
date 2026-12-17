"""Measure the CTE domain and estimate explicitly scoped sensitivity scenarios."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import types


PLAN_SHA = "8b40d8bbd63711aac90f41933e00522e698f0c04469676d6267e973341e40a78"
BACKGROUND_DOMAINS = ((0.1,0.5),(1,3),(7,10),(12,13),(13,15),(20,25),(30,35),(40,45),
                      (60,65),(90,95),(120,125))
SOURCE_2024 = "2024_FLT_coefficients.txt"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def table(raw):
    rows={}
    for line in raw.decode().splitlines():
        terms=line.split()
        if terms and re.fullmatch(r"C[0-2][0-2]",terms[0]):
            rows[int(terms[0][1]),int(terms[0][2])]=list(map(float,terms[1:]))
    if len(rows)!=9 or any(len(r)!=len(BACKGROUND_DOMAINS) for r in rows.values()):
        raise ValueError("Invalid STScI coefficient table")
    return rows


def detector_pins(path, name, plan):
    file=path/name
    with file.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=plan["files"][name]:
            raise ValueError(f"Reference image changed: {name}")
    with fits.open(file,memmap=True) as image:
        sci,=[t for t in image if t.name=="SCI" and t.header["CCDCHIP"]==2]
        if sci.data.shape!=(2051,4096) or any(sci.header.get(k)!=0 for k in ("LTV1","LTV2")):
            raise ValueError(f"Reference image geometry differs: {name}")
        return sci.data.copy()


def diagnostics(args, plan, helper, observations):
    folder=args.images
    source_plan=json.loads(checked(folder/"protocollo.json",plan["measurementPlanSha256"]))
    config=source_plan["gaia"]["ngc1850"]
    cats, *_ = helper.parse_catalog(checked(folder/"ngc1850-gaia-asu.tsv",config["catalogSha256"]),config)
    catalog={row[0]:row for row in cats if row[0] in observations}
    if catalog.keys()!=observations.keys():
        raise ValueError("Selected catalogue IDs differ")
    receipts=json.loads(checked(folder/"acquisizione-fits.json",plan["imageReceiptSha256"]))
    cte_coeff=table(checked(args.directory/SOURCE_2024,plan["files"][SOURCE_2024]))
    previous="coeffs_f502n_f606w_ngc104_2011.txt"
    checked(args.directory/previous,plan["files"][previous])
    dark=detector_pins(args.directory,"55515589i_drk.fits",plan)
    trace, data=[],{sid:{} for sid in catalog}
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
            if (h["PROPOSID"]!=11923 or h["FLUXCORR"]!="COMPLETE" or h["PCTECORR"]!="OMIT" or
                    h["PCTETAB"].strip()!="N/A" or h["FLATCORR"]!="COMPLETE" or
                    h["DARKCORR"]!="COMPLETE" or h["FLSHFILE"].strip()!="N/A" or h["FLASHDUR"]!=0 or
                    h["CHINJECT"].strip()!="NONE" or h["CCDAMP"]!="C"):
                raise ValueError("Image calibration state differs")
            sci,=[t for t in image if t.name=="SCI" and t.header["CCDCHIP"]==2]
            hdr=sci.header
            flatname=h["PFLTFILE"].split("$")[-1]
            flat=detector_pins(args.directory,flatname,plan)
            x,y=int(-hdr["LTV1"]),int(-hdr["LTV2"])
            height,width=sci.data.shape
            if (x,y,width,height)!=(1019,1027,1024,1024):
                raise ValueError("Unexpected subarray geometry")
            bounded=np.s_[y:y+height,x:x+width]
            ver=hdr["EXTVER"]
            err,dq=image["ERR",ver].data,image["DQ",ver].data
            flat_sub,dark_sub=flat[bounded],dark[bounded]
            if flat_sub.shape!=sci.data.shape or dark_sub.shape!=sci.data.shape:
                raise ValueError("CRDS footprint differs")
            seconds=float(h["EXPTIME"])
            mjd=float(h["EXPSTART"])
            dt=Time((mjd+float(h["EXPEND"]))/2,format="mjd").jyear-2016.0
            sky=[]
            for row in catalog.values():
                _,ra,dec,pmra,pmdec,*_=row
                sky.append([(ra+pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))))%360,dec+pmdec*dt/3_600_000])
            pixels=WCS(hdr,fobj=image).all_world2pix(np.asarray(sky),0,tolerance=1e-6,quiet=True)
            prefix=f"{h['ROOTNAME']}-raw.header"
            with io.BytesIO(checked(args.directory/prefix,plan["files"][prefix])) as stream:
                rawhdr,rawsci=fits.Header.fromfile(stream),fits.Header.fromfile(stream)
            if ((rawhdr["ROOTNAME"],rawhdr["CCDAMP"],rawsci["CCDCHIP"],rawsci["NAXIS1"],rawsci["NAXIS2"])
                    !=(h["ROOTNAME"],"C",2,1024,1024) or rawhdr["PCTECORR"]!="OMIT"):
                raise ValueError("RAW and FLT header geometry differ")
            trace.append(dict(filter=f,dataset=h["ROOTNAME"],scienceRows=height,rawRows=rawsci["NAXIS2"],
                              rawColumns=rawsci["NAXIS1"],amplifier="C",seconds=seconds,mjd=mjd,
                              darkTime=h["DARKTIME"],darkFile=h["DARKFILE"],flatFile=flatname,
                              noPixelCteCorrectionRecorded=True))
            for sid,(xx,yy) in zip(catalog,pixels,strict=True):
                status, measured, _=helper.measure(sci.data,err,dq,xx,yy,seconds,source_plan)
                if status!="measured":
                    raise ValueError("Selected source failed replay")
                field="rateElectronsPerSecond"
                np.testing.assert_allclose(measured[field],observations[sid][f][field],rtol=2e-12,atol=0)
                radius=source_plan["annulusPixels"][-1]
                xmin,xmax=int(round(xx))-radius,int(round(xx))+radius
                ymin,ymax=int(round(yy))-radius,int(round(yy))+radius
                yy_ix,xx_ix=np.mgrid[ymin:ymax+1,xmin:xmax+1]
                rr=(yy_ix-yy)**2+(xx_ix-xx)**2
                good=(rr>=source_plan["annulusPixels"][0]**2)&(rr<=radius**2)
                yy_ix,xx_ix=yy_ix[good],xx_ix[good]
                detector_sky=sci.data[yy_ix,xx_ix]*flat_sub[yy_ix,xx_ix]/h["PHTRATIO"]
                detector_dark=dark_sub[yy_ix,xx_ix]
                sky_exp=float(np.median(detector_sky+seconds*detector_dark))
                sky_dark=float(np.median(detector_sky+float(h["DARKTIME"])*detector_dark))
                signal=measured[field]*seconds/h["PHTRATIO"]
                distance=yy+y
                if not 0<distance<=plan["referenceDetectorRows"]:
                    raise ValueError("Invalid row transfer distance")
                output=dict(filter=f,electrons3px=signal,parallelTransferRowsApprox=float(distance),
                            skyPlusDarkExpTime=sky_exp,skyPlusDarkDarkTime=sky_dark)
                models=[]
                if plan["fluxInDomainElectrons"][0]<=signal<=plan["fluxInDomainElectrons"][1]:
                    for index,(lo,hi) in enumerate(BACKGROUND_DOMAINS):
                        if lo<=min(sky_exp,sky_dark)<=max(sky_exp,sky_dark)<=hi:
                            d=mjd-plan["cteDateOriginMjd"]
                            logf=math.log10(signal)
                            loss=math.fsum(c[index]*d**i*logf**j for (i,j),c in cte_coeff.items())
                            loss*=distance/plan["referenceDetectorRows"]
                            models.append(dict(backgroundInterval=[lo,hi],lossMag=loss,
                                               extraFluxFraction=10**(0.4*loss)-1,
                                               sameFilterAsMonitor=(f=="F502N")))
                output["monitorScenarios"]=models
                output["withinMonitorFluxRange"]=plan["fluxInDomainElectrons"][0]<=signal<=plan["fluxInDomainElectrons"][1]
                data[sid][f]=output
    if len(trace)!=3 or any(len(x)!=3 for x in data.values()):
        raise ValueError("Incomplete visit")
    return trace,data


def main(args):
    p=args.directory
    plan=json.loads(checked(p/"protocollo.json",PLAN_SHA))
    report=json.loads(checked(args.images/"riscontro.json",plan["measuredSha256"]))
    prior=json.loads(checked(args.corrected,plan["residualSha256"]))
    obs=next(x["measurements"] for x in report["fields"] if x["field"]=="ngc1850")
    src=checked(args.images/"verifica.py",plan["helperSha256"])
    helper=types.ModuleType("frozen_measurement")
    exec(compile(src,"v667","exec"),helper.__dict__)
    helper.np,helper.SkyCoord,helper.u,helper.cKDTree=np,SkyCoord,u,cKDTree
    trace,measurements=diagnostics(args,plan,helper,obs)
    required=[]
    for result in prior["results"]:
        sid=result["sourceId"]
        for row in result["ratios"]:
            if row["radiusPixels"]!=3:
                continue
            r=row["correctedResidual"]
            differential=2.5*math.log10(1+r)
            required.append(dict(sourceId=sid,numerator=row["numerator"],residual=r,
                                 requiredDifferentialLossMag=differential,
                                 requiredLossFractionInLosingBandIfOtherLossless=1-10**(-0.4*abs(differential)),
                                 losingBand="F656N" if differential>0 else row["numerator"]))
    return dict(schema=plan["schema"],planSha256=PLAN_SHA,frames=trace,measurements=measurements,
                necessaryDifferentialLosses=required,appliedCteCorrection=False,scientificClosures=0)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("site","directory","images","corrected"):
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