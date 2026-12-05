from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

root=Path(__file__).resolve().parent
source=Path("O:/BKL046-UVIS-F814W-replica-archivio-v1")
fpr=Path("O:/BKL046-UVIS-F814W-omega-FPR-v1")
old=Path("O:/BKL046-Omega-UVIS-veto-ADC-v1")
pam_source=Path("O:/BKL046-NGC2808-F814W-UVIS-v1")
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import numpy as np

def load(path, pin):
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==pin,path.name
    return path

def stamp(row, point, radius, cap, config, centroid, pam):
    w,offset,matrix,s,e,q,exptime=row
    pred=offset+np.asarray(w.all_world2pix(np.asarray(point)[None,:],0,quiet=True))[0]@matrix
    if not np.isfinite(pred).all():
        return None
    x,y=np.rint(pred).astype(int)
    ny,nx=s.shape
    if not (cap<=x<nx-cap and cap<=y<ny-cap):
        return None
    center=centroid(s,e,q,pred,config)
    if center is None or np.linalg.norm(center-pred)>3:
        return dict(status="CENTROID_UNVERIFIED")
    x,y=np.rint(center).astype(int)
    if not (cap<=x<nx-cap and cap<=y<ny-cap):
        return dict(status="STAMP_OUTSIDE")
    sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    q_data=q.section[sl]
    v=np.asarray(s.section[sl],dtype=float)*pam[sl]/exptime*float(s.header["PHOTFLAM"])
    err=e.section[sl]
    center_world=w.all_pix2world(np.linalg.solve(matrix.T,center-offset)[None,:],0)[0]
    return dict(status="STAMP",flags=q_data,data=v,good=np.isin(q_data,[0,64])&np.isfinite(v)&np.isfinite(err)&(err>0),
                sky=center_world.tolist())

def compare(a,b,rr,p):
    if len(a)!=1 or len(b)!=1:
        return dict(status="NO_UNIQUE_FULL_SHORT_STAMP",footprints=[len(a),len(b)])
    a,b=a[0],b[0]
    if a["status"]!="STAMP" or b["status"]!="STAMP":
        return dict(status="CENTROID_UNVERIFIED",stamps=[a["status"],b["status"]])
    sep=SkyCoord(*a["sky"],unit="deg").separation(SkyCoord(*b["sky"],unit="deg")).arcsec
    aperture=rr<=p["radius"]
    good=a["good"]&b["good"]
    measure=good&aperture
    coverage=float(measure.sum()/aperture.sum())
    extra=dict(centroidSeparationArcsec=float(sep),commonSupport=coverage)
    if sep>p["maximumCentroidOffsetArcsec"]:
        return dict(extra,status="CENTROIDS_DISAGREE")
    if any(np.any(r["flags"][aperture]&(256|2048)) for r in (a,b)):
        return dict(extra,status="SATURATION_IN_SHORT")
    if coverage<p["supportAtLeast"] or not good[rr<=3].all():
        return dict(extra,status="INSUFFICIENT_COMMON_SUPPORT")
    rows=[]
    for lo,hi in p["sky"]:
        sky=(rr>=lo)&(rr<=hi)&good
        if sky.sum()<100:
            return dict(extra,status="INSUFFICIENT_SKY")
        flux=[float((r["data"][measure]-np.median(r["data"][sky])).sum()) for r in (a,b)]
        if min(flux)<=0:
            return dict(extra,status="NONPOSITIVE_FLUX")
        rows.append(dict(sky=[lo,hi],flux=flux,symmetricDifferencePct=200*(flux[1]-flux[0])/sum(flux)))
    return dict(extra,status="MEASURED",backgrounds=rows,
                withinFive=all(abs(r["symmetricDifferencePct"])<=p["maximumFluxDifference"] for r in rows))

def main():
    raw=(root/"protocollo.json").read_bytes()
    p=json.loads(raw)
    past=json.loads(load(old/"riscontro-posizioni.json",p["oldAdcReportSha"]).read_bytes())
    baseline=json.loads(load(fpr/"riscontro-astrometria-fpr-v2.json",p["foldsReceiptSha"]).read_bytes())
    ast=json.loads((root/"riscontro-astrometria.json").read_bytes())
    assert ast["protocolSha256"]==p["fprQualitySha"] and ast["catalogueSha256"]==baseline["catalogueSha256"]
    cal_code=load(fpr/"qualifica-astrometria-fpr-v2.py",p["fprProgramSha"])
    centroid=runpy.run_path(str(cal_code))["astro"]["centroid"]
    calibration=source/"riscontro-carica-omega-uvis-f814w.json"
    c=json.loads(load(calibration,baseline["priorReportSha256"]).read_bytes())
    meta={}
    for leaf,pin in (("riscontro-impronte-omega12339.json","footprintA"),("riscontro-impronte-omega15594.json","footprintB")):
        meta.update({x["root"]:x for x in json.loads(load(source/leaf,p[pin]).read_bytes())["frames"]})
    pam={v["chip"]:fits.getdata(load(pam_source/v["file"],v["sha256"]),v["hdu"])
         for v in json.loads(load(pam_source/"pam-pins.json",c["pamReceiptSha256"]).read_bytes())}
    assert set(pam)=={1,2}
    first=p["firstReference"]
    cap=max(x[1] for x in p["sky"])
    rr=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    records=[]
    with ExitStack() as stack:
        tables={}
        for rid in [first,*p["roots"]]:
            observed=meta[rid]
            path=load(source/"flc"/observed["leaf"],observed["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            assert h[0].header["ROOTNAME"].lower()==rid and h[0].header["FILTER"]=="F814W"
            exptime=h[0].header["EXPTIME"]
            assert exptime==40
            tables[rid]={}
            for s in (x for x in h if x.name=="SCI"):
                chip=s.header["CCDCHIP"]
                fit=(baseline if rid==first else ast)["frames"][rid]["chips"][str(chip)]
                if fit["status"]!="PASS":
                    continue
                coeff=np.asarray(fit["coef"])
                tables[rid][chip]=(WCS(s.header,fobj=h).celestial,coeff[0],np.eye(2)+coeff[1:]/4096,
                                   s,h["ERR",s.ver],h["DQ",s.ver],exptime)
        for match in past["matches"]:
            support=match["support"][first]
            if not (len(support)==1 and support[0]["clean"]):
                continue
            qa,qb=(past["clusters"][rid][index] for rid,index in zip(("idva07osq","idva07owq"),match["pair"],strict=True))
            pa,pb=(SkyCoord(*v["sky"],unit="deg") for v in (qa,qb))
            mid=pa.directional_offset_by(pa.position_angle(pb),pa.separation(pb)/2)
            point=[mid.ra.deg,mid.dec.deg]
            by_root={}
            for rid,t in tables.items():
                by_root[rid]=[st for chip,row in t.items()
                              if (st:=stamp(row,point,p["radius"],cap,c["effectiveProtocol"],centroid,pam[chip])) is not None]
            records.append(dict(adcPair=match["pair"],midpoint=point,secondReferences={
                rid:compare(by_root[first],by_root[rid],rr,p) for rid in p["roots"]}))
    assert len(records)==6
    summary={}
    for rid in p["roots"]:
        runs=[v["secondReferences"][rid] for v in records]
        summary[rid]=dict(measurable=sum(v["status"]=="MEASURED" for v in runs),
                          passing=sum(v.get("withinFive",False) for v in runs))
    result=dict(protocolSha256=sha256(raw).hexdigest(),registeredChips=ast["chipExposurePasses"],
          previouslyShortCleanPairs=len(records),secondReferenceSummary=summary,
          qualifiedPairs=sum(any(x.get("withinFive",False) for x in row["secondReferences"].values()) for row in records),
          scientificClosures=0,nativeRuns=0,records=records)
    out=root/"riscontro.json"
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if sys.argv[1:]==["--verify"]:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps({k:v for k,v in result.items() if k!="records"},indent=2))

if __name__=="__main__":
    main()
