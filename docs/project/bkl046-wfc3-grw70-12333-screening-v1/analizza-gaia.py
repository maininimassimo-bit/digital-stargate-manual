from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import combinations
import json
from math import log10
from pathlib import Path
from statistics import mean, median
import sys
import warnings

PINS = {
    "riscontro.json": "58b20ab81e85342bcbbe73c3b76a1178bc4af1f442ef057d235ee728b18e0079",
    "misura.py": "c599fc1030d9d71232232a76bc1231d433ea8af04a75d6c9bac3a83fe48310a1",
    "acquisizione.json": "bb1da29d2c2b0bbf9c57721df25f8bbfc539b4215c381aecd367474b002867b5",
    "protocollo.json": "8a49840ac729095a0d53b629a569a56ead0a34790efdb54500e079aa196c2a7f",
}
GAIA="07fa2bacf40e1bce6fe47a810f8fef2abacfa160ff9b34a209ce746d3b67aed0"
DONOR="e3e51a7dbabb8ca2ca83252d1a823e3b962f7f3d9983481d357e094984f9f188"
BASE="d1af7eabd01ae174dca9606f6e9e78a97f2e86f034932f9df7eb01b19c667452"
BANDS=("F438W","F606W","F814W")


def checked(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input changed: {path}")
    return raw


def helper(path,pin,name):
    ns={"__name__":"verified_helper"}
    exec(compile(checked(path,pin),str(path),"exec"),ns)
    return ns[name]


def freeze(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as dst:
            dst.write(raw)
    return sha256(raw).hexdigest()


def main():
    root,parent,deps,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import astropy
    import astropy.units as u
    from astropy.coordinates import CartesianRepresentation, Distance, ICRS, SkyCoord, get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    measure=helper(parent/"misura.py",PINS["misura.py"],"measure")
    donor=helper(root/"donor-11907.py",DONOR,"donor_peak")
    configs={n:json.loads(checked(parent/n,h)) for n,h in PINS.items() if n.endswith(".json")}
    control=json.loads(checked(root/"riscontro-centro.json",BASE))
    p=configs["protocollo.json"]
    prior=configs["riscontro.json"]["rows"]
    files={r["file"]:r["sha256"] for a in configs["acquisizione.json"]["records"] for r in a["entries"]}
    gaia,=[row for row in DictReader(StringIO(checked(root/"gaia.csv",GAIA).decode()))
           if row["source_id"]=="1686708050268594944"]
    star=SkyCoord(ra=float(gaia["ra"])*u.deg,dec=float(gaia["dec"])*u.deg,
                  distance=Distance(parallax=float(gaia["parallax"])*u.mas),
                  pm_ra_cosdec=float(gaia["pmra"])*u.mas/u.yr,pm_dec=float(gaia["pmdec"])*u.mas/u.yr,
                  radial_velocity=26*u.km/u.s,obstime=Time(float(gaia["ref_epoch"]),format="jyear",scale="tcb"),frame="icrs")
    pams={int(k):fits.getdata(BytesIO(checked(parent/f"UVIS{k}wfc3_map.fits",pin))) for k,pin in p["pam"].items()}
    params=dict(donorHalfBoxPx=20,exclusionAroundPeakPx=4,minimumDonorPeakElectrons=1000,
                minimumProminenceRatio=3,maximumDonorAgreementPx=1.5)
    protocol=freeze(root/"protocollo-gaia.json",dict(schema="BKL046_GRW70_12333_PROPAGATED_TARGET_V1",pins=PINS,
        gaia=GAIA,donor=DONOR,trainingCorrectionReport=BASE,parameters=params,
        selection="All 12333 exposures with header seeds. Require exclusive triplets by chip, visit, dither and time.",
        scope="Space motion and geometric Earth parallax, propagated to midpoint with the built-in ephemeris; no image-based absolute astrometry.",
        transfer="Require three donors and predict each center from the other two. Score UVIS1 by the unweighted visit mean against the historical correction.",
        aperture="Exactly the primary 12333 WCS, DQ, PAM and dual-radius rules after replacing only the initial sky coordinates."))
    rows={}
    for original in prior:
        if "seedXY" not in original:
            continue
        name=original["file"]
        chip=original["chip"]
        result=dict(file=name,visit=original["visit"],band=original["band"],chip=chip,dither=original["dither"],
                    beforeState=original["state"],startMjd=original["startMjd"],exptimeSeconds=original["exptimeSeconds"],
                    fluxCalibratedRadii={})
        with fits.open(BytesIO(checked(parent/"source"/name,files[name])),memmap=False) as h:
            hdr=h[0].header
            sci,=[ext for ext in h if ext.name=="SCI" and ext.header["CCDCHIP"]==chip]
            sh=sci.header
            err,dq=(h[k,sh["EXTVER"]].data for k in ("ERR","DQ"))
            wcs=WCS(sh,h).celestial
            prev=np.array(wcs.world_to_pixel_values(hdr["RA_TARG"],hdr["DEC_TARG"]))
            if np.linalg.norm(prev-original["seedXY"])>1e-8:
                raise ValueError(f"Original seed did not replay: {name}")
            epoch=Time((hdr["EXPSTART"]+hdr["EXPEND"])/2,format="mjd",scale="utc")
            body=CartesianRepresentation(star.apply_space_motion(new_obstime=epoch).cartesian.xyz.to(u.au))
            earth=SkyCoord(ICRS(body-get_body_barycentric("earth",epoch,ephemeris="builtin")))
            seed=np.array(wcs.world_to_pixel_values(earth.ra.deg,earth.dec.deg))
            if not np.isfinite(seed).all():
                raise ValueError(f"Invalid projected seed: {name}")
            result.update(seedXY=seed.tolist(),headerToPropagatedPx=float(np.linalg.norm(prev-seed)))
            height,width=sci.shape
            result["state"]="GAIA_SEED_OUTSIDE"
            if 28<=seed[0]<width-28 and 28<=seed[1]<height-28:
                result["state"]=measure(np,sci.data.astype(float),err.astype(float),dq,pams[chip],seed,sh,p,result)
            if donor(np,sci.data,dq,prev,params) is not None:
                result["hasHeaderDonor"]=True
            else:
                result["hasHeaderDonor"]=False
            result["hasPropagatedDonor"]=donor(np,sci.data,dq,seed,params) is not None
        rows[name]=result
    inputs=defaultdict(list)
    for row in rows.values():
        inputs[row["visit"],row["chip"],tuple(row["dither"])].append(row)
    cohorts=[dict(visit=v,chip=chip,dither=d,frames=[r["file"] for r in group])
             for (v,chip,d),group in sorted(inputs.items())
             if len(group)==3 and {r["band"] for r in group}==set(BANDS)
             and max(r["startMjd"] for r in group)-min(r["startMjd"] for r in group)<=p["maxTripletSpanDays"]]
    group_rows=[]
    for entry in cohorts:
        group=[rows[name] for name in entry["frames"]]

        available=[r["band"] for r in group if r["hasPropagatedDonor"]]
        item=dict(visit=entry["visit"],chip=entry["chip"],dither=entry["dither"],files=entry["frames"],propagatedDonors=available,
                  directComplete=all(r["state"]=="MEASURED_BOTH_RADII" for r in group))
        if item["directComplete"]:
            flux={r["band"]:r["fluxCalibratedRadii"] for r in group}
            growth={b:2500*log10(v["10"]/v["5"]) for b,v in flux.items()}
            item["apertureGrowthMmag"]={f"{a}-{b}":growth[a]-growth[b] for a,b in combinations(BANDS,2)}
        if len(available)==3:
            arrays={}
            for row in group:
                name,chip=row["file"],row["chip"]
                with fits.open(BytesIO(checked(parent/"source"/name,files[name])),memmap=False) as h:
                    sci,=[ext for ext in h if ext.name=="SCI" and ext.header["CCDCHIP"]==chip]
                    sh=sci.header.copy()
                    err,dq=(h[k,sh["EXTVER"]].data for k in ("ERR","DQ"))
                    wcs=WCS(sh,h).celestial
                    peak=donor(np,sci.data,dq,row["seedXY"],params)
                    sky=wcs.pixel_to_world_values(*peak["xy"])
                    arrays[row["band"]]=(row,wcs,sky,sh,sci.data.astype(float),err.astype(float),dq.copy())
            alternate={}
            for band,(row,wcs,_,header,sci,err,dq) in sorted(arrays.items()):
                positions=np.array([wcs.world_to_pixel_values(*a[2]) for b,a in arrays.items() if b!=band])
                result=dict(file=row["file"],exptimeSeconds=row["exptimeSeconds"],fluxCalibratedRadii={})
                alternate[band]=result
                if not np.isfinite(positions).all():
                    result["state"]="DONOR_NONFINITE"
                    continue
                spread=float(np.linalg.norm(positions[0]-positions[1]))
                x,y=predicted=positions.mean(axis=0)
                result.update(donorSeparationPx=spread,seedXY=predicted.tolist())
                if spread>params["maximumDonorAgreementPx"]:
                    result["state"]="DONOR_DISAGREEMENT"
                elif not (28<=x<sci.shape[1]-28 and 28<=y<sci.shape[0]-28):
                    result["state"]="PREDICTED_BOUNDARY"
                else:
                    result["state"]=measure(np,sci,err,dq,pams[row["chip"]],predicted,header,p,result)
            item["crossBandStates"]=alternate
            if all(r["state"]=="MEASURED_BOTH_RADII" for r in alternate.values()):
                growth={b:2500*log10(r["fluxCalibratedRadii"]["10"]/r["fluxCalibratedRadii"]["5"])
                        for b,r in alternate.items()}
                item["crossBandGrowthMmag"]={f"{a}-{b}":growth[a]-growth[b] for a,b in combinations(BANDS,2)}

        group_rows.append(item)
    if len(rows)!=sum("seedXY" in r for r in prior):
        raise ValueError("Comparison scope differs")
    to_compare=[rows[name] for g in group_rows for name in g["files"]]
    distances=[r["headerToPropagatedPx"] for r in rows.values()]
    completed=[g for g in group_rows if "crossBandGrowthMmag" in g]
    by_visit=defaultdict(list)
    for g in completed:
        if g["chip"]==1:
            by_visit[g["visit"]].append(g["crossBandGrowthMmag"])
    correction=control["summary"]["fixedCorrectionMmag"]
    transfer=[]
    for visit, readings in sorted(by_visit.items()):
        own={c:mean(m[c] for m in readings) for c in correction}
        transfer.append(dict(visit=visit,dithers=len(readings),beforeMmag=own,
                             afterMmag={c:value-correction[c] for c,value in own.items()},
                             ditherDifferenceRangeMmag={c:max(m[c] for m in readings)-min(m[c] for m in readings)
                                                        for c in correction}))

    out=dict(transferUVIS1=transfer,frames=len(rows),ditherGroups=len(group_rows),headerCounts=dict(Counter(r["beforeState"] for r in rows.values())),
             propagatedCounts=dict(Counter(r["state"] for r in rows.values())),
             seedShiftPx=dict(min=min(distances),median=median(distances),max=max(distances)),
             headerDonors=sum(r["hasHeaderDonor"] for r in to_compare),propagatedDonors=sum(r["hasPropagatedDonor"] for r in to_compare),
             propagatedGroupDonorCounts=dict(Counter(str(len(g["propagatedDonors"])) for g in group_rows)),
             completeGroups=sum(g["directComplete"] for g in group_rows),
             crossBandCompleteGroups=[{k:g[k] for k in ("visit","chip","dither","crossBandGrowthMmag")}
                                      for g in group_rows if "crossBandGrowthMmag" in g])
    pin=freeze(output,dict(protocolSha256=protocol,summary=out,rows=list(rows.values()),groups=group_rows,
                           scientificClosures=0,nativeExecutions=0))
    print(pin,json.dumps(out,sort_keys=True))


if __name__=="__main__":
    main()






