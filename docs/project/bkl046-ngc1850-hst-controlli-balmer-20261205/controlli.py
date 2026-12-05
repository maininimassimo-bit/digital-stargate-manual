import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


TRIPLETS = (("F467M","F487N","F547M"),("F645N","F656N","F689M"))


def checked(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: digest mismatch")
    return raw


def neighbourhood(catalog, plan):
    target,=[r for r in catalog if r["source_id"]==plan["targetGaiaId"]]
    ra,dec=float(target["ra"]),float(target["dec"])
    cos_dec=np.cos(np.deg2rad(dec))
    offsets=np.array([[3600*(float(r["ra"])-ra)*cos_dec,3600*(float(r["dec"])-dec)] for r in catalog])
    matched=[]
    for i,r in enumerate(catalog):
        if r is target:
            continue
        if not all(r[k] for k in ("pmra","pmdec","ruwe","bp_rp")):
            continue
        if float(r["ruwe"])>plan["astrometricQuality"]["maximumRUWE"] or r["duplicated_source"].lower()=="true":
            continue
        dg=float(r["phot_g_mean_mag"])-float(target["phot_g_mean_mag"])
        dc=float(r["bp_rp"])-float(target["bp_rp"])
        wide=plan["widerColorMagnitudeCut"]
        if abs(dg)>wide["maxAbsG"] or abs(dc)>wide["maxAbsBPRP"]:
            continue
        if np.linalg.norm(offsets[i])<plan["targetExclusionArcsec"]:
            continue
        distances=np.linalg.norm(offsets-offsets[i],axis=1)
        distances[i]=np.inf
        gap=float(distances.min())
        if gap<plan["gaiaIsolationArcsecFromAnyCatalogueRow"]:
            continue
        narrow=plan["nearbyColorMagnitudeCut"]
        matched.append((r,dict(dg=dg,dColor=dc,nearestGaiaArcsec=gap,
                               nearby=abs(dg)<=narrow["maxAbsG"] and abs(dc)<=narrow["maxAbsBPRP"])))
    return target,matched


def epoch_positions(rows,year):
    result=[]
    for r in rows:
        a,b,ap,bp=map(float,(r["ra"],r["dec"],r["pmra"],r["pmdec"]))
        result.append([a+ap*(year-2016)/(3_600_000*np.cos(np.deg2rad(b))),b+bp*(year-2016)/3_600_000])
    return result


def estimate_at(sci,err,dq,wcs,position,plan,area,ee,band,flam,count_per_second):
    if not np.all(np.isfinite(position)):
        return dict(status="outside detector")
    px,py=position
    x0,y0=map(round,position)
    if x0<19 or y0<19 or x0+19>=sci.shape[1] or y0+19>=sci.shape[0]:
        return dict(status="outside detector")
    window=np.s_[y0-19:y0+20,x0-19:x0+20]
    data=sci[window].astype(float)
    eps=err[window].astype(float)
    valid=(dq[window]==0)&np.isfinite(data)&np.isfinite(eps)&(eps>0)
    y,x=np.mgrid[y0-19:y0+20,x0-19:x0+20]
    near=valid&(np.hypot(x-px,y-py)<=2)
    if not np.any(near):
        return dict(status="no valid peak")
    ind=np.unravel_index(np.argmax(np.where(near,data,-np.inf)),data.shape)
    peak=(int(x[ind]),int(y[ind]))
    shift=float(np.hypot(peak[0]-px,peak[1]-py))
    if shift>plan["maximumPeakDistancePixel"]:
        return dict(status="peak too far",shiftPixel=shift)
    radial=np.hypot(x-peak[0],y-peak[1])
    j,k=plan["skyInnerOuterPixel"]
    sky=(radial>=j)&(radial<=k)
    usable=sky&valid
    if usable.sum()<.75*sky.sum():
        return dict(status="insufficient valid background",shiftPixel=shift)
    bg=np.median(data[usable])
    sigbg=1.253*np.median(eps[usable])/np.sqrt(usable.sum())
    stamp_area=area(wcs,x.ravel(),y.ravel(),.25).reshape(x.shape)
    values={}
    for radius in (plan["primaryApertureRadiusPixel"],plan["otherRadiusPixel"]):
        core=radial<=radius
        if np.any(core&~valid):
            values[str(radius)]=dict(status="flagged core",invalidPixels=int((core&~valid).sum()))
            continue
        pixel_area=stamp_area[core]
        relative=pixel_area/.04**2
        net=np.sum((data[core]-bg)*relative)
        sigma=np.sqrt(np.sum((eps[core]*relative)**2)+(sigbg*relative.sum())**2)
        fraction=ee(band,float(np.sqrt(pixel_area.mean())*radius))
        factor=flam*count_per_second/fraction
        values[str(radius)]=dict(status="measured",density=float(net*factor),snr=float(net/sigma))
    return dict(status="measured",shiftPixel=shift,values=values)


def measure(path,record,rows,baseline,plan,helpers):
    raw=checked(path,record["sha256"])
    assert len(raw)==record["size"]
    with fits.open(path,memmap=False) as ff:
        primary=ff[0].header
        sci,=[r for r in ff if r.name=="SCI"]
        assert sci.header["CCDCHIP"]==2
        wcs=WCS(sci.header,fobj=ff)
        year=Time((primary["EXPSTART"]+primary["EXPEND"])/2,format="mjd",scale="utc").jyear
        world=epoch_positions(rows,year)
        outputs=[]
        for pos in wcs.all_world2pix(world,0):
            outputs.append(estimate_at(sci.data,ff["ERR",sci.ver].data,ff["DQ",sci.ver].data,wcs,pos,plan,
                                       *helpers,record["band"],baseline["photflamHeader"],1/primary["EXPTIME"]))
    return outputs


def ratios(by_band, baseline, radii, plan):
    out=[]
    for triplet in TRIPLETS:
        left, line, right=triplet
        a,b,c=(baseline[n]["pivotAngstrom"] for n in triplet)
        w=(b-a)/(c-a)
        for radius in radii:
            row=dict(band=line,radiusPixel=radius)
            details=[by_band[n].get("values",{}).get(str(radius),{}) for n in triplet]
            if any(d.get("status")!="measured" for d in details):
                row.update(status="aperture unavailable")
            elif min(details[0]["snr"],details[2]["snr"])<plan["minimumContinuumDiagonalSNR"]:
                row.update(status="continuum below SNR cut")
            else:
                continuum=(1-w)*details[0]["density"]+w*details[2]["density"]
                row.update(status="measured",contrast=details[1]["density"]/continuum-1)
            out.append(row)
    return out


def statistics(target, controls):
    result=[]
    for t in target:
        for population in ("nearby","wider"):
            values=[r["contrast"] for c in controls if population=="wider" or c["matching"]["nearby"]
                    for r in c["bandContrast"] if r["band"]==t["band"] and r["radiusPixel"]==t["radiusPixel"]
                    and r["status"]=="measured"]
            candidate=dict(band=t["band"],radiusPixel=t["radiusPixel"],population=population,count=len(values))
            if values:
                candidate.update(median=float(np.median(values)), minimum=min(values), maximum=max(values),
                                 negative=sum(v<0 for v in values))
                if "contrast" in t:
                    candidate.update(target=t["contrast"],lowerRank=1+sum(v<=t["contrast"] for v in values),
                                     rankDenominator=1+len(values))
            result.append(candidate)
    return result


def main():
    directory, original, corrections, output=map(Path,sys.argv[1:])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(checked(directory/"piano.json","69119732cfff19082d09e0240e9c8aeda9b3cb8eecb1be7fb8951fbe5118845a"))
    catalog=list(csv.DictReader(io.StringIO(checked(directory/"gaia.csv",
                           "322dcd98b222a17a9a7681c8279fd04b418ca8d70b4bc7e27ac85a3821c9d612").decode())))
    assert len(catalog)==3308 and len({r["source_id"] for r in catalog})==len(catalog)
    manifest=json.loads(checked(original/"acquisizione.json","4e9a3a5aed9c0c773c782247dec3a27a5223813b31860789371b80ed691c9400"))
    baseline=json.loads(checked(original/"riscontro-consolidato.json","d2ddd4cb24605e2a6d5ca8c4c4dac0c1aacd0defcf4e83809c21e3afd58c4d0a"))["files"]
    corrected=json.loads(checked(corrections/"riscontro.json","9a2622cd9a5e80b1312c5e4d461e3ce2bf165000f4eb6cee86373088fa50424a"))
    source={"__name__":"fixed_area"}
    raw=checked(corrections/"correggi.py","56bf922b6db2835da2918b6e4c191b741d2693bbb73eda5b75716fa006ee0add")
    exec(compile(raw,"fixed-area","exec"),source)
    ee=source["ee_function"](checked(corrections/"wfc3uvis2_aper_007_syn.csv","57dfa01d79a27d4dd16bb69ee03ecc7bd104c7b2df1ab8ca0b7f8ef450f311e2"))
    target, candidates=neighbourhood(catalog,plan)
    all_rows=[target]+[r for r,stats in candidates]
    bands=set(x for row in TRIPLETS for x in row)
    measured={r["band"]:measure(original/r["file"],r,all_rows,baseline[r["band"]],plan,(source["area"],ee))
              for r in manifest if r["band"] in bands}
    radii=[plan["primaryApertureRadiusPixel"],plan["otherRadiusPixel"]]
    blank=dict(dg=0,dColor=0,nearby=False)
    derived=[]
    for i,(r,stats) in enumerate([(target,blank)]+candidates):
        by_band={band:measurements[i] for band,measurements in measured.items()}
        derived.append(dict(sourceId=r["source_id"],matching=stats,measurements=by_band,
                            bandContrast=ratios(by_band,baseline,radii,plan)))
    tgt,*controls=derived
    for t in tgt["bandContrast"]:
        reference,=[r for r in corrected["contrasts"] if r["band"]==t["band"]
                    and r["radiusPixel"]==t["radiusPixel"] and r["centerMethod"]=="peak"
                    and tuple(r["anchors"]) in {("F467M","F547M"),("F645N","F689M")}]
        assert abs(t["contrast"]-reference["excessFraction"])<1e-10
    result=dict(schema="BKL046_HST_BALMER_MATCHED_FIELD_CONTROLS_V1",
                catalogueRows=len(catalog),target=tgt, controls=controls,
                statistics=statistics(tgt["bandContrast"],controls),
                independentSpectrumQualified=False,spectralTypeMatched=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
