"""Measure fixed-factor PSF transfer to untouched ZTF visits and sky positions."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

ROOT = Path(__file__).parent
CUTOUTS = Path("O:/BKL046-ZTF-M20-Replica-Pulita-2020-20261208")
PLAN_PIN = "752d78b9316bb899e7e2f802e4337eb47583390e89776b048ecf7a11ad9e77e6"
ACQ_PIN = "ea7cd2571e83dd89ffee6d2148b58088463a0e851aed3353f7cc09d4a0eb57e2"
AXIS = np.arange(-4,5)
Y, X = np.meshgrid(AXIS,AXIS,indexing="ij")
NUISANCE,_ = np.linalg.qr(np.column_stack((np.ones(X.size),X.ravel(),Y.ravel())))
warnings.filterwarnings("ignore",category=FITSFixedWarning)


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def read_image(raw):
    if raw.startswith(bytes((31,139))):
        raw = gzip.decompress(raw)
    with fits.open(BytesIO(raw), memmap=False) as hdus:
        hdus.verify("exception")
        return hdus[0].data.copy(),hdus[0].header.copy()


def prepare_catalogue(raw, exploratory):
    records = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    ids = {row["objID"] for row in records}
    if len(ids) != len(records):
        raise ValueError("Repeated PS1 identifier")
    xy = np.array([(float(r["raMean"]),float(r["decMean"])) for r in records])
    projected = xy*np.array([np.cos(np.deg2rad(np.median(xy[:,1]))),1])*3600
    selected=[]
    def magnitude(row):
        try:
            return float(row["rMeanPSFMag"])
        except (ValueError,TypeError):
            return float("nan")
    neighbour_mags=np.array([magnitude(row) for row in records])

    for i,rec in enumerate(records):
        try:
            r,error,kron = (float(rec[key]) for key in ("rMeanPSFMag","rMeanPSFMagErr","rMeanKronMag"))
            count = int(rec["nr"])
        except (ValueError,TypeError):
            continue
        if not (15 <= r <= 19.5 and 0 <= error <= .03 and count >= 4 and abs(r-kron) <= .12 and kron>0):
            continue
        dist_sq = np.sum((projected-projected[i])**2,axis=1)
        if exploratory is None:
            isolated = np.count_nonzero(dist_sq < 12**2) == 1
        else:
            neighbours = (dist_sq < exploratory["maximumNeighbourRadiusArcsec"]**2)
            neighbours[i] = False
            mags = neighbour_mags[neighbours]
            isolated = bool(np.isfinite(mags).all() and (mags > 0).all() and
                            np.sum(10**(-0.4*(mags-r))) <= exploratory["maximumNeighbourFluxFraction"])
        if isolated:
            selected.append(i)
    return [records[i]["objID"] for i in selected],xy[selected]


def psf_grid(entry,factors):
    data,hdr = read_image(exact(ROOT/"psf"/entry["file"],entry["sha256"]))
    if (data.shape != (23,23) or not np.isfinite(data).all() or hdr["PIXELSUM"] != 1
            or abs(data.sum(dtype=np.float64)-1)>1e-5 or not np.isfinite(hdr["FWHM"])
            or np.unravel_index(data.argmax(),data.shape) != (11,11)):
        raise ValueError("Invalid archive PSF")
    negative = float(-np.minimum(data,0).sum(dtype=np.float64))
    if not 0 <= negative <= .02:
        raise ValueError("Unqualified negative PSF mass")
    data = np.maximum(data.astype(float),0)
    data /= data.sum()
    axis = np.arange(23)-11
    grid = {}
    for factor in factors:
        if factor == 1:
            grid[factor]=data
        else:
            moved=axis/factor
            horizontal=np.stack([np.interp(moved,axis,row,left=0,right=0) for row in data])
            resized=np.stack([np.interp(moved,axis,row,left=0,right=0) for row in horizontal.T]).T
            grid[factor]=resized/resized.sum()
    return grid,float(hdr["FWHM"]),negative


def shift(profile,dx,dy):
    x=11+AXIS-dx
    y=11+AXIS-dy
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=x-ix,y-iy
    output=(np.outer(1-b,1-a)*profile[np.ix_(iy,ix)]+np.outer(1-b,a)*profile[np.ix_(iy,ix+1)]
            +np.outer(b,1-a)*profile[np.ix_(iy+1,ix)]+np.outer(b,a)*profile[np.ix_(iy+1,ix+1)])
    total=output.sum()
    return output/total if .90<=total<=1.00001 else None


def measure(ref, products, profile, factors, ids, sky):
    images=[]
    for kind in ("sciimg","mskimg"):
        entry = products[ref,kind]
        if entry["file"] != f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits":
            raise ValueError("Cutout identity differs")
        images.append(read_image(exact(CUTOUTS/entry["file"],entry["sha256"])))
    (data,hdr),(mask,mask_hdr)=images
    if ((hdr["FIELDID"],hdr["CCDID"],hdr["QID"],hdr["FILTERID"],hdr["INFOBITS"]) != (282,11,2,2,0)
            or hdr["OBSJD"]!=mask_hdr["OBSJD"] or mask_hdr["FIELDID"] != 282 or mask_hdr["FILTERID"] != 2
            or not hdr["SATURATE"]>0 or not np.isfinite(hdr["MAGZP"])):
        raise ValueError("Cutout headers differ")
    if profile["file"] != f"ztf_{ref}_000282_zr_c11_o_q2_sciimgdaopsfcent.fits":
        raise ValueError("PSF identity differs")
    grid,fwhm,negative = psf_grid(profile,factors)
    x,y = WCS(hdr).celestial.world_to_pixel_values(sky[:,0],sky[:,1])
    mx,my = WCS(mask_hdr).celestial.world_to_pixel_values(sky[:,0],sky[:,1])
    photometry,failures = {},Counter()
    for i,identifier in enumerate(ids):
        position = [x[i],y[i],mx[i],my[i]]
        if not np.isfinite(position).all():
            failures["wcs"]+=1
            continue
        ix,iy,jx,jy=np.rint(position).astype(int)
        a,b,c,d=ix+AXIS,iy+AXIS,jx+AXIS,jy+AXIS
        if min(a[0],b[0],c[0],d[0])<0 or max(a[-1]-data.shape[1],b[-1]-data.shape[0],
                                            c[-1]-mask.shape[1],d[-1]-mask.shape[0])>=0:
            failures["outside"]+=1
            continue
        dx,dy=x[i]-ix,y[i]-iy
        if max(abs(dx-mx[i]+jx),abs(dy-my[i]+jy))>.02:
            failures["maskGridMismatch"]+=1
            continue
        stamp=data[np.ix_(b,a)].astype(float)
        flags=mask[np.ix_(d,c)].astype(np.uint16)
        if not np.isfinite(stamp).all() or np.any(flags & (0xffff ^ 2050)):
            failures["maskOrNonfinite"]+=1
            continue
        if stamp.max() >= .8*hdr["SATURATE"]:
            failures["saturation"]+=1
            continue
        models={f:shift(template,dx,dy) for f,template in grid.items()}
        if any(model is None for model in models.values()):
            failures["insufficientPSFMass"]+=1
            continue
        measured=stamp.ravel()
        residual=measured-NUISANCE@(NUISANCE.T@measured)
        fluxes={}
        for f,model in models.items():
            shape=model.ravel()
            shape=shape-NUISANCE@(NUISANCE.T@shape)
            fluxes[f]=float((shape@residual)/(shape@shape))
        if min(fluxes.values())<=0:
            failures["nonpositiveFlux"]+=1
            continue
        photometry[identifier]={f:float(hdr["MAGZP"]-2.5*np.log10(flux)) for f,flux in fluxes.items()}
    return photometry,{"supported":len(photometry),"rejections":dict(failures),"centerPSFFwhmPixels":fwhm,
                        "clippedNegativeMass":negative}


def outcomes(pairs, visit_data, factors, minimum):
    results=[]
    for item in pairs:
        a,b=item["visits"]
        result=dict(item)
        if a not in visit_data or b not in visit_data:
            result["missingCenterPSF"]=[ref for ref in (a,b) if ref not in visit_data]
        else:
            first,second=visit_data[a],visit_data[b]
            shared=sorted(set(first)&set(second))
            result["sharedStars"]=len(shared)
            if len(shared)>=minimum:
                metrics={}
                for factor in factors:
                    delta=np.array([second[s][factor]-first[s][factor] for s in shared])
                    median=float(np.median(delta))
                    metrics[str(factor)]={"signedMedianMag":median,"absoluteMedianMag":float(np.median(abs(delta))),
                                          "centeredP90Mag":float(np.percentile(abs(delta-median),90))}
                result["widths"]=metrics
        results.append(result)
    return results


def main(output,recovery_pin,explore):
    plan=json.loads(exact(ROOT/"protocollo.json",PLAN_PIN))
    acq=json.loads(exact(ROOT/"acquisizione.json",ACQ_PIN))
    recovery=json.loads(exact(ROOT/"recupero.json",recovery_pin))
    profile={row["ref"]:row for row in acq["psfProducts"]}
    if ({row["ref"] for row in recovery} != {ref for ref,row in profile.items() if row.get("unavailable")} or
            len(recovery)!=len({row["ref"] for row in recovery})):
        raise ValueError("PSF recovery set changed")
    for row in recovery:
        profile[row["ref"]]=row
    index={}
    for leaf in ("acquisizione.json","recupero.json","recupero-2.json"):
        pin = plan["cutoutManifestSha256"][leaf]
        rows=json.loads(exact(CUTOUTS/leaf,pin))
        # The previous archive permits replacements only where the current product was unavailable.
        for row in rows:
            key=row["ref"],row["kind"]
            if key in index and not index[key].get("unavailable"):
                raise ValueError("Unexpected live cutout replacement")
            index[key]=row
    exploratory_pin = "cff6a21883e04d51f9097e151894a71cc808be34ace60a183ce235672f3a2c44" if explore else None
    exploratory = json.loads(exact(ROOT/"protocollo-esplorativo.json",exploratory_pin)) if explore else None
    if exploratory and exploratory["parentProtocolSha256"] != PLAN_PIN:
        raise ValueError("Exploratory plan link changed")
    ids,sky=prepare_catalogue(exact(ROOT/"ps1.csv",acq["catalogSha256"]),exploratory)
    refs=sorted(ref for item in plan["pairs"] for ref in item["visits"])
    factors=tuple(float(plan[key]) for key in ("factorNominal","factorPrimary","factorSecondary"))
    visit_data,counts={},{}
    for ref in refs:
        if not profile[ref].get("unavailable"):
            visit_data[ref],counts[ref]=measure(ref,index,profile[ref],factors,ids,sky)
    results=outcomes(plan["pairs"],visit_data,factors,plan["minimumPairsStars"])
    scored=[entry for entry in results if "widths" in entry]
    comparisons={}
    for f in factors[1:]:
        def differences(metric):
            return [entry["widths"][str(f)][metric]-entry["widths"][str(factors[0])][metric] for entry in scored]
        comparisons[str(f)]={}
        for metric in ("absoluteMedianMag","centeredP90Mag"):
            delta=differences(metric)
            comparisons[str(f)][metric]={"lower":sum(d<0 for d in delta),"equal":sum(d==0 for d in delta),
                                         "higher":sum(d>0 for d in delta),
                                         "medianDifference":float(np.median(delta)) if delta else None}
    report={"schema":"BKL046_ZTF_EPOCH_TRANSFER_RESULT_V1","protocolSha256":PLAN_PIN,
            "acquisitionSha256":ACQ_PIN,"recoverySha256":recovery_pin,"ps1Selection":len(ids),
            "exploratoryRosterSha256":exploratory_pin,"pairsPlanned":len(results),"pairsScored":len(scored),"psfMeasured":len(visit_data),
            "pairs":results,"comparison":comparisons,"visits":counts,
            "nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!="exploratory"):
        raise SystemExit("Expected output, recovery SHA-256, optional exploratory")
    main(Path(sys.argv[1]),sys.argv[2],len(sys.argv)==4)